import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react';
import {
  approveChatCommand,
  approveRunAction,
  checkBackendHealth,
  controlRun,
  createRun,
  ensureSession,
  fetchGitDiff,
  fetchGitStatus,
  fetchLegacyConversations,
  fetchModels,
  fetchRunChildren,
  fetchRunWorkspaceEvidence,
  fetchSettings,
  fetchWorkspaceFileContent,
  fetchWorkspaceFiles,
  getRun,
  listRuns,
  rejectChatCommand,
  runSlashCommand,
  saveSettings,
  setAuthBearerToken,
  streamChat,
  type LegacyConversationItem,
} from '../api/client';
import type {
  BackendModel,
  BackendSettings,
  ChatCapabilities,
  ChatMessage,
  ChatThread,
  GitStatusData,
  GlassDepth,
  HarnessMode,
  InspectorTab,
  ProjectedAttempt,
  ProjectedRunState,
  ProjectedToolStep,
  RoutingPolicy,
  RunEvent,
  RunSnapshot,
  ThemeMode,
  ToastItem,
  WorkspaceDirectory,
  WorkspaceEvidenceFile,
} from '../types/harness';
import { redactSensitiveText } from '../utils/markdown';

/** Normalizes backend workspace file entries (`string` or `{path}` metadata) into strings. */
export function extractWorkspaceFilePaths(list: unknown): string[] {
  if (!Array.isArray(list)) return [];
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of list) {
    let pathValue = '';
    if (typeof item === 'string') {
      pathValue = item;
    } else if (
      item &&
      typeof item === 'object' &&
      'path' in item &&
      typeof (item as { path?: unknown }).path === 'string'
    ) {
      pathValue = (item as { path: string }).path;
    }
    if (pathValue && !seen.has(pathValue)) {
      seen.add(pathValue);
      out.push(pathValue);
    }
  }
  return out;
}

const STORAGE_KEY = 'private-agent-codex:v2';

const ACTIVE_RUN_STATES = new Set([
  'QUEUED',
  'PLANNING',
  'RUNNING',
  'VERIFYING',
  'RECOVERING',
]);
const TERMINAL_RUN_STATES = new Set(['COMPLETED', 'FAILED', 'CANCELLED']);

interface PersistedPreferences {
  theme: ThemeMode;
  glassDepth: GlassDepth;
  piiRedaction: boolean;
  activeThreadId: string;
  threads: ChatThread[];
  capabilities: ChatCapabilities;
  selectedModelId: string;
  inspectorOpen: boolean;
  inspectorTab: InspectorTab;
}

const DEFAULT_CAPABILITIES: ChatCapabilities = {
  webSearch: false,
  terminal: false,
  deepResearch: false,
  autoApprove: false,
  allowWorkspaceContext: true,
  promptEngineer: false,
};

function createId(prefix: string): string {
  return `${prefix}-${Date.now().toString(36)}-${Math.random()
    .toString(36)
    .slice(2, 7)}`;
}

function createEmptyThread(modelId = ''): ChatThread {
  return {
    id: createId('thread'),
    kind: 'chat',
    title: 'New Agent Thread',
    updatedAt: new Date().toISOString(),
    modelId,
    mode: 'agent',
    messages: [],
    attachedFiles: [],
  };
}

function loadPreferences(): PersistedPreferences {
  const fallbackThread = createEmptyThread();
  const defaults: PersistedPreferences = {
    theme: 'dark',
    glassDepth: 'balanced',
    piiRedaction: true,
    activeThreadId: fallbackThread.id,
    threads: [fallbackThread],
    capabilities: DEFAULT_CAPABILITIES,
    selectedModelId: '',
    inspectorOpen:
      typeof window !== 'undefined' ? window.innerWidth >= 1240 : true,
    inspectorTab: 'diff',
  };

  try {
    if (typeof window === 'undefined' || !window.localStorage) {
      return defaults;
    }
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return defaults;
    const parsed = JSON.parse(raw) as Partial<PersistedPreferences>;
    if (!parsed || typeof parsed !== 'object') return defaults;

    const threads =
      Array.isArray(parsed.threads) && parsed.threads.length > 0
        ? parsed.threads.map((t) => ({
            ...t,
            messages: Array.isArray(t.messages)
              ? t.messages.map((m) =>
                  m.isStreaming ? { ...m, isStreaming: false } : m,
                )
              : [],
            attachedFiles: extractWorkspaceFilePaths(t.attachedFiles),
          }))
        : [fallbackThread];

    const activeThreadId =
      typeof parsed.activeThreadId === 'string' &&
      threads.some((t) => t.id === parsed.activeThreadId)
        ? parsed.activeThreadId
        : threads[0].id;

    return {
      theme: parsed.theme === 'light' ? 'light' : 'dark',
      glassDepth:
        parsed.glassDepth === 'subtle' || parsed.glassDepth === 'deep'
          ? parsed.glassDepth
          : 'balanced',
      piiRedaction:
        typeof parsed.piiRedaction === 'boolean' ? parsed.piiRedaction : true,
      activeThreadId,
      threads,
      capabilities: {
        ...DEFAULT_CAPABILITIES,
        ...(parsed.capabilities || {}),
      },
      selectedModelId:
        typeof parsed.selectedModelId === 'string' ? parsed.selectedModelId : '',
      inspectorOpen:
        typeof window !== 'undefined' && window.innerWidth < 1240
          ? false
          : typeof parsed.inspectorOpen === 'boolean'
            ? parsed.inspectorOpen
            : true,
      inspectorTab:
        parsed.inspectorTab === 'files' || parsed.inspectorTab === 'trace'
          ? parsed.inspectorTab
          : 'diff',
    };
  } catch {
    return defaults;
  }
}

function persistPreferencesSafely(prefs: PersistedPreferences): void {
  try {
    if (typeof window === 'undefined' || !window.localStorage) return;
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
  } catch {
    // ignore storage failures
  }
}

/* -------------------------------------------------------------------------- */
/* Run SSE State Projection (mirrors frontend/activity-state.js safely)       */
/* -------------------------------------------------------------------------- */

function computeRunPhase(state: ProjectedRunState): string {
  const labels: Record<string, string> = {
    QUEUED: 'Queued',
    PLANNING: 'Planning',
    RUNNING: 'Running',
    VERIFYING: 'Verifying result',
    RECOVERING: 'Recovering',
    WAITING_FOR_APPROVAL: 'Waiting for approval',
    WAITING_FOR_EXTERNAL_RESOURCE: 'Waiting for provider',
    PAUSED: 'Paused',
    BLOCKED: 'Blocked',
    COMPLETED: 'Completed',
    FAILED: 'Failed',
    CANCELLED: 'Interrupted',
  };
  if (ACTIVE_RUN_STATES.has(state.run.state)) {
    for (const t of state.tools.values()) {
      if (t.status === 'running') return 'Executing tool';
    }
    const attempt = state.currentAttempt
      ? state.attempts.get(state.currentAttempt)
      : undefined;
    if (attempt?.outcome === 'active') {
      return attempt.answer ? 'Receiving output' : 'Calling model';
    }
  }
  return labels[state.run.state] ?? state.run.state;
}

function createProjectedRun(snapshot: RunSnapshot): ProjectedRunState {
  const proj: ProjectedRunState = {
    run: { ...snapshot },
    cursor: 0,
    attempts: new Map(),
    tools: new Map(),
    currentAttempt: snapshot.active_attempt ?? null,
    phase: snapshot.state,
    connection: ACTIVE_RUN_STATES.has(snapshot.state)
      ? 'Connecting'
      : 'Up to date',
    snapshotAt: snapshot.updated_at ?? 0,
    liveAt: 0,
  };
  applyRunSnapshot(proj, snapshot);
  return proj;
}

function getOrCreateAttempt(
  proj: ProjectedRunState,
  id: string,
  model?: string,
): ProjectedAttempt {
  let item = proj.attempts.get(id);
  if (!item) {
    item = {
      id,
      model: model || proj.run.active_model || proj.run.model || 'local',
      outcome: 'active',
      answer: '',
      reasoning: '',
      nextIndex: 0,
      pending: new Map(),
      streaming: false,
    };
    proj.attempts.set(id, item);
  }
  return item;
}

function getOrCreateTool(
  proj: ProjectedRunState,
  id: string,
  name: string,
  args?: Record<string, unknown>,
): ProjectedToolStep {
  let step = proj.tools.get(id);
  if (!step) {
    step = { id, name, status: 'requested' };
    proj.tools.set(id, step);
  }
  if (args) step.arguments = args;
  return step;
}

function applyRunSnapshot(proj: ProjectedRunState, snap: RunSnapshot): void {
  if ((snap.updated_at ?? 0) < proj.snapshotAt) return;
  const staleLive = (snap.updated_at ?? 0) < proj.liveAt;
  const preservedState = proj.run.state;
  const preservedActiveModel = proj.run.active_model;
  const preservedAttempt = proj.run.active_attempt;
  const preservedPending = proj.run.pending_action;
  const preservedInFlight = proj.run.in_flight;
  const preservedBlocker = proj.run.blocker;
  const preservedFinal = proj.run.final_response;

  proj.run = { ...proj.run, ...snap };
  if (staleLive) {
    proj.run.state = preservedState;
    proj.run.active_model = preservedActiveModel;
    proj.run.active_attempt = preservedAttempt;
    proj.run.pending_action = preservedPending;
    proj.run.in_flight = preservedInFlight;
    proj.run.blocker = preservedBlocker;
    proj.run.final_response = preservedFinal;
  } else {
    proj.currentAttempt = snap.active_attempt ?? proj.currentAttempt;
  }

  proj.snapshotAt = snap.updated_at ?? proj.snapshotAt;

  if (snap.attempts) {
    for (const [id, meta] of Object.entries(snap.attempts)) {
      const a = getOrCreateAttempt(proj, id, meta.model);
      if (!staleLive || a.outcome === 'active') {
        a.model = meta.model || a.model;
        a.streaming = Boolean(meta.streaming);
        a.outcome = meta.outcome || a.outcome;
      }
    }
  }

  if (snap.observations) {
    for (const obs of snap.observations) {
      const t = getOrCreateTool(proj, obs.action_id, obs.tool);
      t.output = obs.output;
      t.status = obs.output?.verified ? 'verified' : 'completed';
    }
  }

  if (snap.pending_action) {
    getOrCreateTool(
      proj,
      snap.pending_action.id,
      snap.pending_action.tool,
      snap.pending_action.arguments,
    );
  }

  proj.phase = computeRunPhase(proj);
}

function applyRunEvent(proj: ProjectedRunState, event: RunEvent): boolean {
  if (!event || event.id <= proj.cursor) return false;
  proj.cursor = event.id;
  const p = event.payload || {};
  const current = (event.created_at ?? 0) >= proj.snapshotAt;

  if (
    current &&
    (p.state ||
      'pending_action' in p ||
      'in_flight' in p ||
      event.type === 'model_started' ||
      ['model_completed', 'model_interrupted', 'model_failed'].includes(
        event.type,
      ))
  ) {
    proj.liveAt = Math.max(proj.liveAt, event.created_at ?? 0);
  }

  if (current && typeof p.state === 'string') proj.run.state = p.state;
  if (current && p.blocker !== undefined) {
    proj.run.blocker = p.blocker ? String(p.blocker) : null;
  }
  if (current && 'pending_action' in p) {
    proj.run.pending_action =
      (p.pending_action as RunSnapshot['pending_action']) ?? null;
  }
  if (current && 'in_flight' in p) {
    proj.run.in_flight = (p.in_flight as RunSnapshot['in_flight']) ?? null;
  }
  if (current && typeof p.final_response === 'string') {
    proj.run.final_response = p.final_response;
  }

  if (event.type === 'model_started' && typeof p.attempt_id === 'string') {
    const a = getOrCreateAttempt(
      proj,
      p.attempt_id,
      typeof p.model === 'string' ? p.model : undefined,
    );
    a.streaming = Boolean(p.streaming);
    if (current) {
      a.outcome = 'active';
      proj.currentAttempt = p.attempt_id;
      proj.run.active_attempt = p.attempt_id;
      if (typeof p.model === 'string') proj.run.active_model = p.model;
    }
  } else if (
    (event.type === 'model_token' || event.type === 'model_reasoning_delta') &&
    typeof p.attempt_id === 'string' &&
    typeof p.delta_index === 'number'
  ) {
    const a = getOrCreateAttempt(
      proj,
      p.attempt_id,
      typeof p.model === 'string' ? p.model : undefined,
    );
    if (a.outcome === 'active' || !current) {
      if (p.delta_index >= a.nextIndex && !a.pending.has(p.delta_index)) {
        a.pending.set(p.delta_index, {
          kind: event.type,
          text: String(p.text ?? ''),
        });
        while (a.pending.has(a.nextIndex)) {
          const item = a.pending.get(a.nextIndex)!;
          a.pending.delete(a.nextIndex++);
          if (item.kind === 'model_token') a.answer += item.text;
          else a.reasoning += item.text;
        }
      }
    }
  } else if (
    ['model_completed', 'model_failed', 'model_interrupted'].includes(
      event.type,
    ) &&
    typeof p.attempt_id === 'string'
  ) {
    const a = getOrCreateAttempt(proj, p.attempt_id);
    a.outcome = event.type.slice(6);
    a.classification =
      typeof p.classification === 'string' ? p.classification : undefined;
    if (p.classification === 'tool') a.answer = '';
  } else if (
    (event.type === 'tool_requested' || event.type === 'approval_required') &&
    p.pending_action &&
    typeof p.pending_action === 'object'
  ) {
    const act = p.pending_action as {
      id?: string;
      tool?: string;
      arguments?: Record<string, unknown>;
    };
    if (act.id) getOrCreateTool(proj, act.id, act.tool || 'tool', act.arguments);
  } else if (
    event.type === 'tool_started' &&
    p.in_flight &&
    typeof p.in_flight === 'object'
  ) {
    const act = p.in_flight as {
      id?: string;
      tool?: string;
      arguments?: Record<string, unknown>;
    };
    if (act.id) {
      const t = getOrCreateTool(proj, act.id, act.tool || 'tool', act.arguments);
      t.status = 'running';
      t.startedAt = event.created_at;
    }
  } else if (event.type === 'tool_completed' && Array.isArray(p.observations)) {
    const last = p.observations[p.observations.length - 1] as
      | {
          action_id?: string;
          tool?: string;
          output?: Record<string, unknown>;
        }
      | undefined;
    if (last?.action_id) {
      const t = getOrCreateTool(proj, last.action_id, last.tool || 'tool');
      t.output = last.output;
      t.status = last.output?.verified ? 'verified' : 'completed';
      t.endedAt = event.created_at;
      if (t.startedAt !== undefined && t.endedAt !== undefined) {
        t.duration = Math.max(0, t.endedAt - t.startedAt);
      }
    }
  } else if (event.type === 'tool_failed') {
    for (const t of [...proj.tools.values()].reverse()) {
      if (t.status === 'running') {
        t.status = 'failed';
        t.output = { error: String(p.blocker ?? 'Tool execution failed') };
        break;
      }
    }
  }

  proj.phase = computeRunPhase(proj);
  return true;
}

/* -------------------------------------------------------------------------- */
/* Context                                                                    */
/* -------------------------------------------------------------------------- */

export interface HarnessContextValue {
  backendStatus: 'checking' | 'connected' | 'offline';
  backendError: string | null;
  workspaceRootPath: string;
  models: BackendModel[];
  settings: BackendSettings;
  runs: RunSnapshot[];
  legacyConversations: LegacyConversationItem[];
  threads: ChatThread[];
  activeThread: ChatThread;
  activeRunProjection: ProjectedRunState | null;
  activeRunChildren: RunSnapshot[];
  activeRunEvidence: WorkspaceEvidenceFile[];
  selectedModelId: string;
  capabilities: ChatCapabilities;
  theme: ThemeMode;
  glassDepth: GlassDepth;
  piiRedaction: boolean;
  inspectorOpen: boolean;
  inspectorTab: InspectorTab;
  settingsOpen: boolean;
  commandPaletteOpen: boolean;
  gitStatus: GitStatusData;
  gitDiff: string;
  workspaceDir: WorkspaceDirectory | null;
  previewFile: { path: string; content: string; truncated?: boolean } | null;
  toasts: ToastItem[];
  isStreaming: boolean;

  setInspectorOpen: (open: boolean) => void;
  setInspectorTab: (tab: InspectorTab) => void;
  setSettingsOpen: (open: boolean) => void;
  setCommandPaletteOpen: (open: boolean) => void;
  setSelectedModelId: (modelId: string) => void;
  setThreadMode: (mode: HarnessMode) => void;
  updateCapabilities: (patch: Partial<ChatCapabilities>) => void;
  setTheme: (theme: ThemeMode) => void;
  toggleTheme: () => void;
  setGlassDepth: (depth: GlassDepth) => void;
  setPiiRedaction: (enabled: boolean) => void;

  createNewThread: (mode?: HarnessMode) => void;
  selectThread: (threadId: string) => void;
  selectRun: (runId: string) => void;
  selectLegacyConversation: (item: LegacyConversationItem) => void;
  deleteThread: (threadId: string) => void;

  attachWorkspaceFile: (path: string) => void;
  detachWorkspaceFile: (path: string) => void;
  browseWorkspacePath: (path: string) => Promise<void>;
  openFilePreview: (path: string) => Promise<void>;
  closeFilePreview: () => void;

  sendPrompt: (text: string) => Promise<boolean>;
  stopGeneration: () => void;
  approveCommand: (messageId: string, commandId: string) => Promise<void>;
  rejectCommand: (messageId: string, commandId: string) => Promise<void>;

  decideRunApproval: (
    runId: string,
    actionId: string,
    approved: boolean,
  ) => Promise<void>;
  sendRunControl: (
    runId: string,
    operation: 'pause' | 'resume' | 'cancel' | 'start',
  ) => Promise<void>;
  exportRunTrace: (runId?: string) => void;

  refreshBackendState: () => Promise<void>;
  refreshGit: () => Promise<void>;
  updateBackendSettings: (patch: Record<string, unknown>) => Promise<void>;
  authenticateWithToken: (token: string) => Promise<boolean>;
  pushToast: (toast: Omit<ToastItem, 'id'>) => void;
  dismissToast: (id: string) => void;
}

const HarnessContext = createContext<HarnessContextValue | null>(null);

export function HarnessProvider({ children }: { children: React.ReactNode }) {
  const initial = useMemo(() => loadPreferences(), []);

  const [prefs, setPrefs] = useState<PersistedPreferences>(initial);
  const [backendStatus, setBackendStatus] = useState<
    'checking' | 'connected' | 'offline'
  >('checking');
  const [backendError, setBackendError] = useState<string | null>(null);
  const [workspaceRootPath, setWorkspaceRootPath] = useState<string>(
    'private_agent',
  );
  const [models, setModels] = useState<BackendModel[]>([]);
  const [settings, setSettings] = useState<BackendSettings>({
    settingRoutingPolicy: 'local_only',
  });
  const [runs, setRuns] = useState<RunSnapshot[]>([]);
  const [legacyConversations, setLegacyConversations] = useState<
    LegacyConversationItem[]
  >([]);
  const [runProjections, setRunProjections] = useState<
    Record<string, ProjectedRunState>
  >({});
  const [activeRunChildren, setActiveRunChildren] = useState<RunSnapshot[]>([]);
  const [activeRunEvidence, setActiveRunEvidence] = useState<
    WorkspaceEvidenceFile[]
  >([]);
  const [gitStatus, setGitStatus] = useState<GitStatusData>({
    status: '',
    branch: '',
  });
  const [gitDiff, setGitDiff] = useState('');
  const [workspaceDir, setWorkspaceDir] = useState<WorkspaceDirectory | null>(
    null,
  );
  const [previewFile, setPreviewFile] = useState<{
    path: string;
    content: string;
    truncated?: boolean;
  } | null>(null);

  const [settingsOpen, setSettingsOpen] = useState(false);
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false);
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);

  const chatAbortRef = useRef<AbortController | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);
  const toastTimersRef = useRef<Map<string, number>>(new Map());
  const autoCollapsedByViewportRef = useRef(false);

  const dismissToast = useCallback((id: string) => {
    const timer = toastTimersRef.current.get(id);
    if (timer !== undefined) {
      window.clearTimeout(timer);
      toastTimersRef.current.delete(id);
    }
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const pushToast = useCallback((toast: Omit<ToastItem, 'id'>) => {
    const id = createId('toast');
    setToasts((prev) => [...prev.slice(-3), { ...toast, id }]);
    const timerId = window.setTimeout(() => {
      toastTimersRef.current.delete(id);
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 4500);
    toastTimersRef.current.set(id, timerId);
  }, []);

  useEffect(() => {
    return () => {
      chatAbortRef.current?.abort();
      eventSourceRef.current?.close();
      toastTimersRef.current.forEach((id) => window.clearTimeout(id));
      toastTimersRef.current.clear();
    };
  }, []);

  useEffect(() => {
    persistPreferencesSafely(prefs);
  }, [prefs]);

  useEffect(() => {
    if (typeof document === 'undefined') return;
    document.documentElement.dataset.theme = prefs.theme;
    document.documentElement.dataset.glassDepth = prefs.glassDepth;
  }, [prefs.theme, prefs.glassDepth]);

  useEffect(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return undefined;
    const mql = window.matchMedia('(max-width: 1239px)');
    const handleViewportCollapse = (e: MediaQueryListEvent) => {
      if (e.matches) {
        setPrefs((prev) => {
          if (!prev.inspectorOpen) return prev;
          autoCollapsedByViewportRef.current = true;
          return { ...prev, inspectorOpen: false };
        });
      } else if (autoCollapsedByViewportRef.current) {
        autoCollapsedByViewportRef.current = false;
        setPrefs((prev) => ({ ...prev, inspectorOpen: true }));
      }
    };
    mql.addEventListener('change', handleViewportCollapse);
    return () => mql.removeEventListener('change', handleViewportCollapse);
  }, []);

  const activeThread = useMemo(() => {
    return (
      prefs.threads.find((t) => t.id === prefs.activeThreadId) ??
      prefs.threads[0]
    );
  }, [prefs.activeThreadId, prefs.threads]);

  const selectedModelId = useMemo(() => {
    if (
      prefs.selectedModelId &&
      models.some((m) => m.id === prefs.selectedModelId && m.chat_selectable !== false)
    ) {
      return prefs.selectedModelId;
    }
    const preferredOrder = [
      'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b',
      'nvidia/nvidia/nemotron-3.5-bolt-e4b',
      'nvidia/minimaxai/minimax-m3.1-flash',
    ];
    for (const candidateId of preferredOrder) {
      const match = models.find(
        (m) => m.id === candidateId && m.chat_selectable !== false,
      );
      if (match) return match.id;
    }
    const generalChat = models.find(
      (m) => m.chat_selectable !== false && !m.id.includes('starcoder'),
    );
    const chatSelectable =
      generalChat ?? models.find((m) => m.chat_selectable !== false);
    return (
      chatSelectable?.id ??
      models[0]?.id ??
      prefs.selectedModelId ??
      'ollama/llama3.2'
    );
  }, [models, prefs.selectedModelId]);

  const refreshGit = useCallback(async () => {
    try {
      const [statusData, diffData] = await Promise.all([
        fetchGitStatus(),
        fetchGitDiff(),
      ]);
      setGitStatus(statusData);
      setGitDiff(diffData.diff || '');
    } catch {
      // ignore if backend offline
    }
  }, []);

  const browseWorkspacePath = useCallback(async (path: string) => {
    try {
      const dir = await fetchWorkspaceFiles(path);
      setWorkspaceDir(dir);
    } catch (err) {
      pushToast({
        title: 'Cannot browse workspace',
        description: err instanceof Error ? err.message : String(err),
        tone: 'warning',
      });
    }
  }, [pushToast]);

  const openFilePreview = useCallback(
    async (path: string) => {
      try {
        const res = await fetchWorkspaceFileContent(path);
        setPreviewFile({
          path,
          content: res.content,
          truncated: res.truncated,
        });
      } catch (err) {
        pushToast({
          title: 'Cannot read file',
          description: err instanceof Error ? err.message : String(err),
          tone: 'warning',
        });
      }
    },
    [pushToast],
  );

  const closeFilePreview = useCallback(() => {
    setPreviewFile(null);
  }, []);

  const refreshBackendState = useCallback(async () => {
    try {
      await checkBackendHealth();
      await ensureSession();
      // Backend health + session cookie are verified; unblock UI connected state
      // immediately rather than waiting on slower git diff or Ollama catalog probes.
      setBackendStatus('connected');
      setBackendError(null);

      await Promise.all([
        fetchModels()
          .then((loadedModels) => setModels(loadedModels))
          .catch(() => setModels([])),
        fetchSettings()
          .then((loadedSettings) => setSettings(loadedSettings))
          .catch(() =>
            setSettings({ settingRoutingPolicy: 'local_only' } as BackendSettings),
          ),
        listRuns(true)
          .then((loadedRuns) => setRuns(loadedRuns))
          .catch(() => setRuns([])),
        fetchLegacyConversations()
          .then((loadedLegacy) => setLegacyConversations(loadedLegacy))
          .catch(() => setLegacyConversations([])),
        fetchGitStatus()
          .then((gitS) => setGitStatus(gitS))
          .catch(() => setGitStatus({ status: '', branch: '' })),
        fetchGitDiff()
          .then((gitD) => setGitDiff(gitD.diff || ''))
          .catch(() => setGitDiff('')),
        fetchWorkspaceFiles('.')
          .then((wsDir) => {
            if (wsDir) setWorkspaceDir(wsDir);
          })
          .catch(() => {}),
      ]);

      // Read workspace path unobtrusively
      fetch('/api/runs/tools', { credentials: 'same-origin' })
        .then((r) => (r.ok ? r.json() : null))
        .then((d: { workspace?: string } | null) => {
          if (d?.workspace) setWorkspaceRootPath(d.workspace);
        })
        .catch(() => {});
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      if (msg === 'API_TOKEN_REQUIRED') {
        setBackendStatus('offline');
        setBackendError(
          'Backend requires an API access token. Open Settings to authenticate.',
        );
      } else {
        setBackendStatus('offline');
        setBackendError(
          'FastAPI backend is offline on 127.0.0.1:8002. Start it to chat and execute tasks.',
        );
      }
    }
  }, []);

  useEffect(() => {
    void refreshBackendState();
  }, [refreshBackendState]);

  // Subscribe to SSE stream when active thread is a durable run
  useEffect(() => {
    eventSourceRef.current?.close();
    eventSourceRef.current = null;

    if (activeThread.kind !== 'durable_run' || !activeThread.runId) {
      setActiveRunChildren([]);
      setActiveRunEvidence([]);
      return undefined;
    }

    const runId = activeThread.runId;
    let cancelled = false;

    const loadAndStream = async () => {
      try {
        await ensureSession();
        const snap = await getRun(runId);
        if (cancelled) return;

        let proj = createProjectedRun(snap);
        setRunProjections((prev) => ({ ...prev, [runId]: proj }));
        setRuns((prev) => {
          const exists = prev.some((r) => r.id === runId);
          return exists
            ? prev.map((r) => (r.id === runId ? snap : r))
            : [snap, ...prev];
        });

        fetchRunChildren(runId)
          .then((res) => {
            if (!cancelled) setActiveRunChildren(res.children ?? []);
          })
          .catch(() => {});

        fetchRunWorkspaceEvidence(runId)
          .then((res) => {
            if (!cancelled) setActiveRunEvidence(res.files ?? []);
          })
          .catch(() => {
            if (!cancelled) setActiveRunEvidence([]);
          });

        if (TERMINAL_RUN_STATES.has(snap.state)) {
          return;
        }

        const es = new EventSource(
          `/api/runs/${encodeURIComponent(runId)}/stream?after=0`,
        );
        eventSourceRef.current = es;

        es.onopen = () => {
          if (cancelled) return;
          setRunProjections((prev) => {
            const cur = prev[runId];
            if (!cur) return prev;
            return { ...prev, [runId]: { ...cur, connection: 'Connected' } };
          });
        };

        es.onmessage = (msg) => {
          if (cancelled) return;
          try {
            const event = JSON.parse(msg.data) as RunEvent;
            setRunProjections((prev) => {
              const base = prev[runId] ?? proj;
              const nextProj: ProjectedRunState = {
                ...base,
                run: { ...base.run },
                attempts: new Map(base.attempts),
                tools: new Map(base.tools),
              };
              const changed = applyRunEvent(nextProj, event);
              if (!changed) return prev;
              proj = nextProj;
              return { ...prev, [runId]: nextProj };
            });

            if (
              [
                'approval_required',
                'run_completed',
                'run_failed',
                'run_status',
                'tool_completed',
                'tool_failed',
              ].includes(event.type)
            ) {
              void getRun(runId).then((fresh) => {
                if (cancelled) return;
                setRuns((prev) =>
                  prev.map((r) => (r.id === runId ? fresh : r)),
                );
                setRunProjections((prev) => {
                  const base = prev[runId];
                  if (!base) return prev;
                  const next = {
                    ...base,
                    run: { ...base.run },
                    attempts: new Map(base.attempts),
                    tools: new Map(base.tools),
                  };
                  applyRunSnapshot(next, fresh);
                  if (TERMINAL_RUN_STATES.has(fresh.state)) {
                    next.connection = 'Up to date';
                    es.close();
                  }
                  return { ...prev, [runId]: next };
                });
                if (
                  event.type === 'run_completed' ||
                  event.type === 'tool_completed'
                ) {
                  void refreshGit();
                }
              });
            }
          } catch {
            // ignore parse error
          }
        };

        es.onerror = () => {
          if (cancelled) return;
          void getRun(runId)
            .then((fresh) => {
              if (cancelled) return;
              if (!ACTIVE_RUN_STATES.has(fresh.state)) {
                es.close();
                setRunProjections((prev) => {
                  const cur = prev[runId];
                  if (!cur) return prev;
                  const next = {
                    ...cur,
                    run: { ...cur.run },
                    attempts: new Map(cur.attempts),
                    tools: new Map(cur.tools),
                    connection: 'Up to date' as const,
                  };
                  applyRunSnapshot(next, fresh);
                  return { ...prev, [runId]: next };
                });
              }
            })
            .catch(() => {});
        };
      } catch {
        // ignore offline
      }
    };

    void loadAndStream();

    return () => {
      cancelled = true;
      eventSourceRef.current?.close();
      eventSourceRef.current = null;
    };
  }, [activeThread.kind, activeThread.runId, refreshGit]);

  const setInspectorOpen = useCallback((open: boolean) => {
    autoCollapsedByViewportRef.current = false;
    setPrefs((prev) => ({ ...prev, inspectorOpen: open }));
  }, []);

  const setInspectorTab = useCallback((tab: InspectorTab) => {
    autoCollapsedByViewportRef.current = false;
    setPrefs((prev) => ({ ...prev, inspectorTab: tab, inspectorOpen: true }));
  }, []);

  const setSelectedModelId = useCallback((modelId: string) => {
    setPrefs((prev) => ({
      ...prev,
      selectedModelId: modelId,
      threads: prev.threads.map((t) =>
        t.id === prev.activeThreadId ? { ...t, modelId } : t,
      ),
    }));
  }, []);

  const setThreadMode = useCallback((mode: HarnessMode) => {
    setPrefs((prev) => ({
      ...prev,
      threads: prev.threads.map((t) =>
        t.id === prev.activeThreadId ? { ...t, mode } : t,
      ),
    }));
  }, []);

  const updateCapabilities = useCallback(
    (patch: Partial<ChatCapabilities>) => {
      setPrefs((prev) => ({
        ...prev,
        capabilities: { ...prev.capabilities, ...patch },
      }));
    },
    [],
  );

  const setTheme = useCallback((theme: ThemeMode) => {
    setPrefs((prev) => ({ ...prev, theme }));
  }, []);

  const toggleTheme = useCallback(() => {
    setPrefs((prev) => ({
      ...prev,
      theme: prev.theme === 'dark' ? 'light' : 'dark',
    }));
  }, []);

  const setGlassDepth = useCallback((glassDepth: GlassDepth) => {
    setPrefs((prev) => ({ ...prev, glassDepth }));
  }, []);

  const setPiiRedaction = useCallback((piiRedaction: boolean) => {
    setPrefs((prev) => ({ ...prev, piiRedaction }));
  }, []);

  const createNewThread = useCallback(
    (mode: HarnessMode = 'agent') => {
      const next = createEmptyThread(selectedModelId);
      next.mode = mode;
      setPrefs((prev) => ({
        ...prev,
        activeThreadId: next.id,
        threads: [next, ...prev.threads],
      }));
    },
    [selectedModelId],
  );

  const selectThread = useCallback((threadId: string) => {
    setPrefs((prev) => {
      if (!prev.threads.some((t) => t.id === threadId)) return prev;
      return { ...prev, activeThreadId: threadId };
    });
  }, []);

  const selectRun = useCallback((runId: string) => {
    setPrefs((prev) => {
      const existing = prev.threads.find(
        (t) => t.kind === 'durable_run' && t.runId === runId,
      );
      if (existing) {
        return {
          ...prev,
          activeThreadId: existing.id,
          inspectorTab: 'trace',
        };
      }
      const run = runs.find((r) => r.id === runId);
      const thread: ChatThread = {
        id: `run-thread-${runId}`,
        kind: 'durable_run',
        title: run?.goal || `Run ${runId.slice(0, 8)}`,
        updatedAt: new Date().toISOString(),
        modelId: run?.model || prev.selectedModelId,
        mode: run?.mode === 'plan' ? 'durable_plan' : 'durable_execute',
        messages: [],
        attachedFiles: extractWorkspaceFilePaths(run?.workspace_files),
        runId,
      };
      return {
        ...prev,
        activeThreadId: thread.id,
        threads: [thread, ...prev.threads],
        inspectorTab: 'trace',
      };
    });
  }, [runs]);

  const selectLegacyConversation = useCallback(
    (item: LegacyConversationItem) => {
      setPrefs((prev) => {
        const existingId = `legacy-${item.id}`;
        if (prev.threads.some((t) => t.id === existingId)) {
          return { ...prev, activeThreadId: existingId };
        }
        const thread: ChatThread = {
          id: existingId,
          kind: 'legacy',
          title: item.title || 'Saved Conversation',
          updatedAt:
            typeof item.timestamp === 'number'
              ? new Date(item.timestamp).toISOString()
              : String(item.timestamp || new Date().toISOString()),
          modelId: prev.selectedModelId,
          mode: 'agent',
          messages: [],
          attachedFiles: [],
          legacyHtml: item.html || '',
        };
        return {
          ...prev,
          activeThreadId: thread.id,
          threads: [thread, ...prev.threads],
        };
      });
    },
    [],
  );

  const deleteThread = useCallback((threadId: string) => {
    setPrefs((prev) => {
      const remaining = prev.threads.filter((t) => t.id !== threadId);
      if (remaining.length === 0) {
        const fresh = createEmptyThread(prev.selectedModelId);
        return { ...prev, threads: [fresh], activeThreadId: fresh.id };
      }
      const nextActive =
        prev.activeThreadId === threadId ? remaining[0].id : prev.activeThreadId;
      return { ...prev, threads: remaining, activeThreadId: nextActive };
    });
  }, []);

  const attachWorkspaceFile = useCallback((path: string) => {
    const clean = path.trim().replace(/\\/g, '/').replace(/^\.\//, '');
    if (!clean) return;
    setPrefs((prev) => ({
      ...prev,
      threads: prev.threads.map((t) => {
        if (t.id !== prev.activeThreadId) return t;
        if (t.attachedFiles.includes(clean)) return t;
        if (t.attachedFiles.length >= 4) {
          pushToast({
            title: 'Attachment limit reached',
            description: 'Up to 4 workspace files can be attached per task.',
            tone: 'warning',
          });
          return t;
        }
        return { ...t, attachedFiles: [...t.attachedFiles, clean] };
      }),
    }));
  }, [pushToast]);

  const detachWorkspaceFile = useCallback((path: string) => {
    setPrefs((prev) => ({
      ...prev,
      threads: prev.threads.map((t) =>
        t.id === prev.activeThreadId
          ? {
              ...t,
              attachedFiles: t.attachedFiles.filter((item) => item !== path),
            }
          : t,
      ),
    }));
  }, []);

  const stopGeneration = useCallback(() => {
    if (chatAbortRef.current) {
      chatAbortRef.current.abort();
      chatAbortRef.current = null;
    }
    setIsStreaming(false);
    setPrefs((prev) => ({
      ...prev,
      threads: prev.threads.map((t) =>
        t.id !== prev.activeThreadId
          ? t
          : {
              ...t,
              messages: t.messages.map((m) =>
                m.isStreaming
                  ? {
                      ...m,
                      isStreaming: false,
                      content:
                        m.content || '_(Generation stopped by operator)_',
                    }
                  : m,
              ),
            },
      ),
    }));
  }, []);

  const sendPrompt = useCallback(
    async (rawText: string): Promise<boolean> => {
      const text = rawText.trim();
      if (!text || isStreaming) return false;

      if (backendStatus !== 'connected') {
        pushToast({
          title: 'FastAPI backend offline',
          description:
            'Start the backend server (.\.venv\\Scripts\\python.exe -m backend.api.main) to send prompts.',
          tone: 'warning',
        });
        return false;
      }

      const targetThread = activeThread;
      const chosenModel = selectedModelId || 'ollama/llama3.2';
      const nowIso = new Date().toISOString();

      // If current mode is Durable Run or Plan, dispatch POST /api/runs
      if (
        targetThread.mode === 'durable_execute' ||
        targetThread.mode === 'durable_plan'
      ) {
        try {
          const policy: RoutingPolicy = chosenModel.startsWith('ollama/')
            ? 'local_only'
            : ((settings.settingRoutingPolicy as RoutingPolicy) || 'balanced');
          const run = await createRun({
            goal: text,
            model: chosenModel,
            mode: targetThread.mode === 'durable_plan' ? 'plan' : 'execute',
            workspace_files: targetThread.attachedFiles,
            routing_policy: policy,
            allow_workspace_content:
              targetThread.attachedFiles.length > 0 &&
              prefs.capabilities.allowWorkspaceContext,
          });
          const runThread: ChatThread = {
            id: `run-thread-${run.id}`,
            kind: 'durable_run',
            title: run.goal,
            updatedAt: nowIso,
            modelId: run.model || chosenModel,
            mode: targetThread.mode,
            messages: [],
            attachedFiles: extractWorkspaceFilePaths(run.workspace_files),
            runId: run.id,
          };
          setRuns((prev) => [run, ...prev]);
          setPrefs((prev) => ({
            ...prev,
            activeThreadId: runThread.id,
            inspectorOpen:
              typeof window === 'undefined' || window.innerWidth >= 1240
                ? true
                : prev.inspectorOpen,
            inspectorTab: 'trace',
            threads: [runThread, ...prev.threads],
          }));
          return true;
        } catch (err) {
          pushToast({
            title: 'Failed to launch durable run',
            description: err instanceof Error ? err.message : String(err),
            tone: 'danger',
          });
          return false;
        }
      }

      // Slash command path (/api/hermes/slash)
      const userMsgId = createId('u');
      const assistantMsgId = createId('a');
      const userMessage: ChatMessage = {
        id: userMsgId,
        role: 'user',
        content: text,
        timestamp: nowIso,
        attachedFiles:
          targetThread.attachedFiles.length > 0
            ? [...targetThread.attachedFiles]
            : undefined,
        mode: targetThread.mode,
      };
      const assistantPlaceholder: ChatMessage = {
        id: assistantMsgId,
        role: 'assistant',
        content: '',
        timestamp: nowIso,
        modelId: chosenModel,
        isStreaming: true,
      };

      const derivedTitle =
        targetThread.messages.length === 0
          ? text.length > 48
            ? `${text.slice(0, 48)}…`
            : text
          : targetThread.title;

      const historyPayload = targetThread.messages
        .filter((m) => m.role === 'user' || m.role === 'assistant')
        .map((m) => ({ role: m.role, content: m.content }));

      // Convert legacy thread into live chat thread if user replies inside it
      setPrefs((prev) => ({
        ...prev,
        threads: prev.threads.map((t) =>
          t.id !== targetThread.id
            ? t
            : {
                ...t,
                kind: 'chat',
                title: derivedTitle,
                updatedAt: nowIso,
                modelId: chosenModel,
                messages: [...t.messages, userMessage, assistantPlaceholder],
              },
        ),
      }));

      if (text.startsWith('/')) {
        setIsStreaming(true);
        try {
          const res = await runSlashCommand({
            command: text,
            model: chosenModel,
            allow_private_context: prefs.capabilities.allowWorkspaceContext,
            history: historyPayload,
          });
          const commandsList = Array.isArray(res.commands)
            ? (res.commands as Array<{
                name?: string;
                args_hint?: string;
                description?: string;
              }>)
            : null;
          const replyText =
            typeof res.markdown === 'string'
              ? res.markdown
              : typeof res.output === 'string'
                ? res.output
                : typeof res.message === 'string'
                  ? res.message
                  : commandsList
                    ? `### Available Slash Commands\n${commandsList
                        .map(
                          (c) =>
                            `- \`/${c.name ?? ''}${c.args_hint ? ` ${c.args_hint}` : ''}\` — ${c.description ?? ''}`,
                        )
                        .join('\n')}`
                    : `\`\`\`json\n${JSON.stringify(res, null, 2)}\n\`\`\``;
          setPrefs((prev) => ({
            ...prev,
            threads: prev.threads.map((t) =>
              t.id !== targetThread.id
                ? t
                : {
                    ...t,
                    messages: t.messages.map((m) =>
                      m.id === assistantMsgId
                        ? { ...m, isStreaming: false, content: replyText }
                        : m,
                    ),
                  },
            ),
          }));
        } catch (err) {
          const errMsg = err instanceof Error ? err.message : String(err);
          setPrefs((prev) => ({
            ...prev,
            threads: prev.threads.map((t) =>
              t.id !== targetThread.id
                ? t
                : {
                    ...t,
                    messages: t.messages.map((m) =>
                      m.id === assistantMsgId
                        ? { ...m, isStreaming: false, error: errMsg }
                        : m,
                    ),
                  },
            ),
          }));
        } finally {
          setIsStreaming(false);
        }
        return true;
      }

      // Standard /api/chat SSE stream
      const controller = new AbortController();
      chatAbortRef.current = controller;
      setIsStreaming(true);

      const finalPromptText =
        targetThread.attachedFiles.length > 0
          ? `${text}\n\n[Attached workspace files: ${targetThread.attachedFiles.join(', ')}]`
          : text;

      try {
        await streamChat(
          {
            message: finalPromptText,
            model: chosenModel,
            mode: targetThread.mode === 'chat' ? 'chat' : 'agent',
            web_search: prefs.capabilities.webSearch,
            terminal: prefs.capabilities.terminal,
            deep_research: prefs.capabilities.deepResearch,
            auto_approve: prefs.capabilities.autoApprove,
            prompt_engineer: prefs.capabilities.promptEngineer,
            allow_private_context: prefs.capabilities.allowWorkspaceContext,
            history: historyPayload,
          },
          {
            onDraft: (draft) => {
              const logs = draft.split('\n').filter(Boolean);
              setPrefs((prev) => ({
                ...prev,
                threads: prev.threads.map((t) =>
                  t.id !== targetThread.id
                    ? t
                    : {
                        ...t,
                        messages: t.messages.map((m) =>
                          m.id === assistantMsgId
                            ? { ...m, draftLogs: logs }
                            : m,
                        ),
                      },
                ),
              }));
            },
            onDone: (payload) => {
              const logs = payload.draft
                ? payload.draft.split('\n').filter(Boolean)
                : undefined;
              setPrefs((prev) => ({
                ...prev,
                threads: prev.threads.map((t) =>
                  t.id !== targetThread.id
                    ? t
                    : {
                        ...t,
                        messages: t.messages.map((m) =>
                          m.id === assistantMsgId
                            ? {
                                ...m,
                                isStreaming: false,
                                draftLogs: logs ?? m.draftLogs,
                                content:
                                  payload.final_response ||
                                  (payload.error ? '' : 'Done.'),
                                error: payload.error,
                                pendingCommand: payload.pending_command ?? null,
                              }
                            : m,
                        ),
                      },
                ),
              }));
            },
          },
          controller.signal,
        );
        void refreshGit();
      } catch (err) {
        if ((err as Error)?.name !== 'AbortError') {
          const errMsg = err instanceof Error ? err.message : String(err);
          setPrefs((prev) => ({
            ...prev,
            threads: prev.threads.map((t) =>
              t.id !== targetThread.id
                ? t
                : {
                    ...t,
                    messages: t.messages.map((m) =>
                      m.id === assistantMsgId
                        ? { ...m, isStreaming: false, error: errMsg }
                        : m,
                    ),
                  },
            ),
          }));
        }
      } finally {
        chatAbortRef.current = null;
        setIsStreaming(false);
      }

      return true;
    },
    [
      activeThread,
      backendStatus,
      isStreaming,
      prefs.capabilities,
      pushToast,
      refreshGit,
      selectedModelId,
      settings.settingRoutingPolicy,
    ],
  );

  const approveCommand = useCallback(
    async (messageId: string, commandId: string) => {
      try {
        const res = await approveChatCommand(
          commandId,
          prefs.capabilities.autoApprove,
        );
        setPrefs((prev) => ({
          ...prev,
          threads: prev.threads.map((t) => {
            if (t.id !== prev.activeThreadId) return t;
            const nextMsgs = t.messages.map((m) =>
              m.id !== messageId
                ? m
                : {
                    ...m,
                    pendingCommand: {
                      ...(m.pendingCommand ?? {
                        id: commandId,
                        command: res.command?.command ?? '',
                      }),
                      status: 'approved' as const,
                      execution_result: res.execution_result,
                    },
                  },
            );
            if (res.updated_response?.final_response) {
              nextMsgs.push({
                id: createId('a'),
                role: 'assistant',
                content: res.updated_response.final_response,
                timestamp: new Date().toISOString(),
                modelId: selectedModelId,
                pendingCommand: res.updated_response.pending_command ?? null,
              });
            }
            return { ...t, messages: nextMsgs };
          }),
        }));
        void refreshGit();
      } catch (err) {
        pushToast({
          title: 'Command approval failed',
          description: err instanceof Error ? err.message : String(err),
          tone: 'danger',
        });
      }
    },
    [prefs.capabilities.autoApprove, pushToast, refreshGit, selectedModelId],
  );

  const rejectCommand = useCallback(
    async (messageId: string, commandId: string) => {
      try {
        await rejectChatCommand(commandId);
        setPrefs((prev) => ({
          ...prev,
          threads: prev.threads.map((t) =>
            t.id !== prev.activeThreadId
              ? t
              : {
                  ...t,
                  messages: t.messages.map((m) =>
                    m.id !== messageId || !m.pendingCommand
                      ? m
                      : {
                          ...m,
                          pendingCommand: {
                            ...m.pendingCommand,
                            status: 'rejected',
                          },
                        },
                  ),
                },
          ),
        }));
      } catch (err) {
        pushToast({
          title: 'Command rejection failed',
          description: err instanceof Error ? err.message : String(err),
          tone: 'danger',
        });
      }
    },
    [pushToast],
  );

  const decideRunApproval = useCallback(
    async (runId: string, actionId: string, approved: boolean) => {
      try {
        const fresh = await approveRunAction(runId, actionId, approved);
        setRuns((prev) => prev.map((r) => (r.id === runId ? fresh : r)));
        setRunProjections((prev) => {
          const cur = prev[runId];
          if (!cur) return prev;
          const next = {
            ...cur,
            run: { ...cur.run },
            attempts: new Map(cur.attempts),
            tools: new Map(cur.tools),
          };
          applyRunSnapshot(next, fresh);
          return { ...prev, [runId]: next };
        });
        pushToast({
          title: approved ? 'Action approved' : 'Action denied',
          tone: approved ? 'success' : 'warning',
        });
      } catch (err) {
        pushToast({
          title: 'Approval decision failed',
          description: err instanceof Error ? err.message : String(err),
          tone: 'danger',
        });
      }
    },
    [pushToast],
  );

  const sendRunControl = useCallback(
    async (
      runId: string,
      operation: 'pause' | 'resume' | 'cancel' | 'start',
    ) => {
      try {
        const fresh = await controlRun(runId, operation);
        setRuns((prev) => prev.map((r) => (r.id === runId ? fresh : r)));
        setRunProjections((prev) => {
          const cur = prev[runId];
          if (!cur) return prev;
          const next = {
            ...cur,
            run: { ...cur.run },
            attempts: new Map(cur.attempts),
            tools: new Map(cur.tools),
          };
          applyRunSnapshot(next, fresh);
          return { ...prev, [runId]: next };
        });
      } catch (err) {
        pushToast({
          title: `Could not ${operation} run`,
          description: err instanceof Error ? err.message : String(err),
          tone: 'danger',
        });
      }
    },
    [pushToast],
  );

  const exportRunTrace = useCallback(
    (runId?: string) => {
      const targetId = runId || activeThread.runId || runs[0]?.id;
      const targetRun =
        (targetId ? runProjections[targetId]?.run : undefined) ??
        runs.find((r) => r.id === targetId);
      const payload = targetRun
        ? JSON.stringify(targetRun, null, 2)
        : JSON.stringify(activeThread, null, 2);
      const safeText = prefs.piiRedaction
        ? redactSensitiveText(payload)
        : payload;
      const blob = new Blob([safeText], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${targetId || activeThread.id}-trace.json`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      pushToast({
        title: 'Exported JSON trace',
        description: prefs.piiRedaction ? 'PII patterns redacted.' : undefined,
        tone: 'success',
      });
    },
    [activeThread, prefs.piiRedaction, pushToast, runProjections, runs],
  );

  const updateBackendSettings = useCallback(
    async (patch: Record<string, unknown>) => {
      await saveSettings(patch);
      await refreshBackendState();
      pushToast({
        title: 'Settings saved',
        tone: 'success',
      });
    },
    [pushToast, refreshBackendState],
  );

  const authenticateWithToken = useCallback(
    async (token: string): Promise<boolean> => {
      setAuthBearerToken(token);
      try {
        await refreshBackendState();
        pushToast({ title: 'Authenticated', tone: 'success' });
        return true;
      } catch {
        return false;
      }
    },
    [pushToast, refreshBackendState],
  );

  const activeRunProjection = useMemo(() => {
    if (activeThread.kind !== 'durable_run' || !activeThread.runId) return null;
    return runProjections[activeThread.runId] ?? null;
  }, [activeThread.kind, activeThread.runId, runProjections]);

  const value: HarnessContextValue = {
    backendStatus,
    backendError,
    workspaceRootPath,
    models,
    settings,
    runs,
    legacyConversations,
    threads: prefs.threads,
    activeThread,
    activeRunProjection,
    activeRunChildren,
    activeRunEvidence,
    selectedModelId,
    capabilities: prefs.capabilities,
    theme: prefs.theme,
    glassDepth: prefs.glassDepth,
    piiRedaction: prefs.piiRedaction,
    inspectorOpen: prefs.inspectorOpen,
    inspectorTab: prefs.inspectorTab,
    settingsOpen,
    commandPaletteOpen,
    gitStatus,
    gitDiff,
    workspaceDir,
    previewFile,
    toasts,
    isStreaming,
    setInspectorOpen,
    setInspectorTab,
    setSettingsOpen,
    setCommandPaletteOpen,
    setSelectedModelId,
    setThreadMode,
    updateCapabilities,
    setTheme,
    toggleTheme,
    setGlassDepth,
    setPiiRedaction,
    createNewThread,
    selectThread,
    selectRun,
    selectLegacyConversation,
    deleteThread,
    attachWorkspaceFile,
    detachWorkspaceFile,
    browseWorkspacePath,
    openFilePreview,
    closeFilePreview,
    sendPrompt,
    stopGeneration,
    approveCommand,
    rejectCommand,
    decideRunApproval,
    sendRunControl,
    exportRunTrace,
    refreshBackendState,
    refreshGit,
    updateBackendSettings,
    authenticateWithToken,
    pushToast,
    dismissToast,
  };

  return (
    <HarnessContext.Provider value={value}>{children}</HarnessContext.Provider>
  );
}

export function useHarnessStore(): HarnessContextValue {
  const ctx = useContext(HarnessContext);
  if (!ctx) {
    throw new Error('useHarnessStore must be used inside HarnessProvider');
  }
  return ctx;
}
