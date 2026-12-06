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
  STORAGE_KEY,
  VRAM_BUDGET_GB,
  buildRedactedTraceObject,
  createSeedState,
  redactPii,
} from '../data/seed';
import type {
  AuditRetention,
  GlassDepth,
  LocalModel,
  Message,
  PrivacySettings,
  RunRecord,
  SendPromptOptions,
  Session,
  StudioState,
  ThemeMode,
  ToastItem,
  ToolStep,
  VaultEntry,
  VaultTag,
  ViewId,
} from '../types/workspace';

const VALID_VIEWS: readonly ViewId[] = ['workspace', 'runs', 'vault', 'models'];
const VALID_THEMES: readonly ThemeMode[] = ['dark', 'light'];
const VALID_DEPTHS: readonly GlassDepth[] = ['subtle', 'balanced', 'deep'];
const VALID_RETENTION: readonly AuditRetention[] = ['session', '7d', '30d'];
const VALID_TAGS: readonly VaultTag[] = [
  'Architecture',
  'Prompts',
  'Research',
  'Policies',
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isString(value: unknown): value is string {
  return typeof value === 'string';
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

function isBoolean(value: unknown): value is boolean {
  return typeof value === 'boolean';
}

function isValidHashView(hash: string): ViewId | null {
  const clean = hash.replace(/^#\/?/, '').trim().toLowerCase();
  if ((VALID_VIEWS as readonly string[]).includes(clean)) {
    return clean as ViewId;
  }
  return null;
}

function isValidMessage(value: unknown): value is Message {
  if (!isRecord(value)) return false;
  return (
    isString(value.id) &&
    (value.role === 'user' ||
      value.role === 'assistant' ||
      value.role === 'system') &&
    isString(value.content) &&
    isString(value.timestamp)
  );
}

function isValidSession(value: unknown): value is Session {
  if (!isRecord(value)) return false;
  return (
    isString(value.id) &&
    isString(value.title) &&
    isString(value.updatedAt) &&
    isString(value.modelId) &&
    Array.isArray(value.messages) &&
    value.messages.every(isValidMessage)
  );
}

function isValidToolStep(value: unknown): value is ToolStep {
  if (!isRecord(value)) return false;
  return (
    isString(value.id) &&
    isString(value.name) &&
    isString(value.summary) &&
    isString(value.status) &&
    isFiniteNumber(value.durationMs)
  );
}

function isValidRunRecord(value: unknown): value is RunRecord {
  if (!isRecord(value)) return false;
  return (
    isString(value.id) &&
    isString(value.sessionId) &&
    isString(value.sessionTitle) &&
    isString(value.title) &&
    isString(value.modelId) &&
    isString(value.modelName) &&
    isString(value.status) &&
    isString(value.startedAt) &&
    isFiniteNumber(value.durationMs) &&
    isFiniteNumber(value.tokensPerSec) &&
    isFiniteNumber(value.totalTokens) &&
    isString(value.tracePayload) &&
    Array.isArray(value.steps) &&
    value.steps.every(isValidToolStep)
  );
}

function isValidVaultEntry(value: unknown): value is VaultEntry {
  if (!isRecord(value)) return false;
  return (
    isString(value.id) &&
    isString(value.title) &&
    isString(value.tag) &&
    (VALID_TAGS as readonly string[]).includes(value.tag) &&
    isBoolean(value.pinned) &&
    isString(value.updatedAt) &&
    isString(value.summary) &&
    isString(value.content)
  );
}

function isValidLocalModel(value: unknown): value is LocalModel {
  if (!isRecord(value)) return false;
  return (
    isString(value.id) &&
    isString(value.name) &&
    isString(value.family) &&
    isString(value.quantization) &&
    isFiniteNumber(value.vramGb) &&
    isFiniteNumber(value.contextWindow) &&
    isFiniteNumber(value.tokensPerSec) &&
    (value.status === 'loaded' ||
      value.status === 'standby' ||
      value.status === 'available') &&
    isString(value.description)
  );
}

function isValidPrivacy(value: unknown): value is PrivacySettings {
  if (!isRecord(value)) return false;
  return (
    isBoolean(value.airGappedMode) &&
    isBoolean(value.piiRedaction) &&
    isString(value.auditRetention) &&
    (VALID_RETENTION as readonly string[]).includes(value.auditRetention) &&
    isString(value.theme) &&
    (VALID_THEMES as readonly string[]).includes(value.theme) &&
    isString(value.glassDepth) &&
    (VALID_DEPTHS as readonly string[]).includes(value.glassDepth)
  );
}

function isValidStudioState(value: unknown): value is StudioState {
  if (!isRecord(value)) return false;
  if (
    !isString(value.activeView) ||
    !(VALID_VIEWS as readonly string[]).includes(value.activeView)
  ) {
    return false;
  }
  if (!isString(value.activeSessionId)) return false;
  if (
    !Array.isArray(value.sessions) ||
    value.sessions.length === 0 ||
    !value.sessions.every(isValidSession)
  ) {
    return false;
  }
  if (!Array.isArray(value.runs) || !value.runs.every(isValidRunRecord)) {
    return false;
  }
  if (!Array.isArray(value.vault) || !value.vault.every(isValidVaultEntry)) {
    return false;
  }
  if (
    !Array.isArray(value.models) ||
    value.models.length === 0 ||
    !value.models.every(isValidLocalModel)
  ) {
    return false;
  }
  if (!isValidPrivacy(value.privacy)) return false;

  const hasActiveSession = value.sessions.some(
    (s) => s.id === value.activeSessionId,
  );
  if (!hasActiveSession) return false;

  return true;
}

function loadInitialState(): StudioState {
  const seed = createSeedState();
  const hashView =
    typeof window !== 'undefined'
      ? isValidHashView(window.location.hash)
      : null;

  try {
    if (typeof window === 'undefined' || !window.localStorage) {
      return hashView ? { ...seed, activeView: hashView } : seed;
    }
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return hashView ? { ...seed, activeView: hashView } : seed;
    }
    const parsed: unknown = JSON.parse(raw);
    if (!isValidStudioState(parsed)) {
      return hashView ? { ...seed, activeView: hashView } : seed;
    }
    // Clear any leftover streaming flags from an interrupted session reload
    const sanitizedSessions = parsed.sessions.map((session) => ({
      ...session,
      messages: session.messages.map((msg) =>
        msg.isStreaming ? { ...msg, isStreaming: false } : msg,
      ),
    }));
    return {
      ...parsed,
      sessions: sanitizedSessions,
      activeView: hashView ?? parsed.activeView,
    };
  } catch {
    return hashView ? { ...seed, activeView: hashView } : seed;
  }
}

function persistStateSafely(state: StudioState): void {
  try {
    if (typeof window === 'undefined' || !window.localStorage) return;
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Silently ignore QuotaExceededError or disabled localStorage
  }
}

function createId(prefix: string): string {
  const rand = Math.random().toString(36).slice(2, 7);
  return `${prefix}-${Date.now().toString(36)}-${rand}`;
}

function formatSafeTitle(
  rawText: string,
  maxLength: number,
  applyRedaction: boolean,
): string {
  const source = applyRedaction ? redactPii(rawText) : rawText;
  if (source.length <= maxLength) return source;
  const candidate = source.slice(0, maxLength);
  const lastSpace = candidate.lastIndexOf(' ');
  if (lastSpace > 10) {
    return `${candidate.slice(0, lastSpace)}…`;
  }
  return source;
}

function buildSynthesizedReply(
  prompt: string,
  model: LocalModel,
  options: SendPromptOptions,
  vaultEntries: VaultEntry[],
): { text: string; matchedVaultTitle: string | null } {
  const lower = prompt.toLowerCase();
  const matched =
    vaultEntries.find(
      (entry) =>
        lower.includes(entry.tag.toLowerCase()) ||
        entry.title
          .toLowerCase()
          .split(/\s+/)
          .some((word) => word.length > 4 && lower.includes(word)),
    ) ?? (options.capabilities.localMemory ? vaultEntries[0] ?? null : null);

  const memoryNote =
    options.capabilities.localMemory && matched
      ? `Cross-referenced local Vault entry **${matched.title}** (\`${matched.tag}\`).`
      : 'Executed purely from active session context.';

  const sandboxNote = options.capabilities.fileSandbox
    ? 'Tool execution remained bounded inside `./sandbox/` with no host writes.'
    : 'Read-only inference mode (File Sandbox disabled).';

  const groundingNote = options.capabilities.webGrounding
    ? 'External grounding citations verified for this turn.'
    : 'Air-gapped local execution — zero outbound network requests.';

  const text = `Processed with **${model.name}** (\`${model.quantization}\`, \`${model.tokensPerSec.toFixed(1)} tok/s\`).

### Execution Summary
- **Context:** ${memoryNote}
- **Isolation:** ${sandboxNote}
- **Network Posture:** ${groundingNote}

\`\`\`json
{
  "model": "${model.id}",
  "quantization": "${model.quantization}",
  "localMemory": ${options.capabilities.localMemory},
  "fileSandbox": ${options.capabilities.fileSandbox},
  "webGrounding": ${options.capabilities.webGrounding}
}
\`\`\`

Ready for follow-up instructions or trace inspection in **Runs & Telemetry**.`;

  return {
    text,
    matchedVaultTitle: matched ? matched.title : null,
  };
}

export interface CreateVaultEntryInput {
  title: string;
  tag: VaultTag;
  summary: string;
  content: string;
  pinned?: boolean;
}

export interface StudioContextValue {
  state: StudioState;
  activeView: ViewId;
  activeSession: Session;
  loadedModels: LocalModel[];
  activeModel: LocalModel | null;
  isStreaming: boolean;
  streamingSessionId: string | null;
  toasts: ToastItem[];
  commandPaletteOpen: boolean;
  setCommandPaletteOpen: (open: boolean) => void;
  selectedRunId: string | null;
  setSelectedRunId: (runId: string | null) => void;
  openRunInspector: (runId: string) => void;
  selectedVaultEntryId: string | null;
  setSelectedVaultEntryId: (entryId: string | null) => void;
  openVaultEntry: (entryId: string) => void;
  navigate: (view: ViewId) => void;
  selectSession: (sessionId: string) => void;
  createSession: (title?: string) => Session;
  setSessionModel: (sessionId: string, modelId: string) => void;
  sendPrompt: (
    sessionId: string,
    prompt: string,
    options: SendPromptOptions,
  ) => boolean;
  stopStreaming: () => void;
  retryMessageError: (sessionId: string, messageId: string) => void;
  approveToolStep: (runId: string, stepId?: string) => void;
  denyToolStep: (runId: string, stepId?: string) => void;
  approveRun: (runId: string) => void;
  pauseRun: (runId: string) => void;
  retryRun: (runId: string) => void;
  exportRunTrace: (run: RunRecord) => void;
  exportLatestTrace: () => void;
  createVaultEntry: (input: CreateVaultEntryInput) => VaultEntry;
  updateVaultEntry: (
    id: string,
    patch: Partial<Omit<VaultEntry, 'id'>>,
  ) => void;
  togglePinVaultEntry: (id: string) => void;
  deleteVaultEntry: (id: string) => void;
  toggleModelLoad: (modelId: string) => void;
  updatePrivacy: (patch: Partial<PrivacySettings>) => void;
  toggleTheme: () => void;
  resetWorkspaceData: () => void;
  pushToast: (toast: Omit<ToastItem, 'id'>) => void;
  dismissToast: (id: string) => void;
}

const StudioContext = createContext<StudioContextValue | null>(null);

export function StudioProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<StudioState>(loadInitialState);
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [selectedVaultEntryId, setSelectedVaultEntryId] = useState<
    string | null
  >(null);
  const [streamingSessionId, setStreamingSessionId] = useState<string | null>(
    null,
  );

  const streamTimerRef = useRef<number | null>(null);
  const activeStreamMetaRef = useRef<{
    streamId: string;
    sessionId: string;
    messageId: string;
    runId: string;
    fullText: string;
  } | null>(null);
  const lastDeletedVaultRef = useRef<{
    entry: VaultEntry;
    index: number;
  } | null>(null);
  const toastTimersRef = useRef<Map<string, number>>(new Map());

  const dismissToast = useCallback((id: string) => {
    const existingTimer = toastTimersRef.current.get(id);
    if (existingTimer !== undefined) {
      window.clearTimeout(existingTimer);
      toastTimersRef.current.delete(id);
    }
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const pushToast = useCallback(
    (toast: Omit<ToastItem, 'id'>) => {
      const id = createId('toast');
      setToasts((prev) => [...prev.slice(-3), { ...toast, id }]);
      const timerId = window.setTimeout(() => {
        toastTimersRef.current.delete(id);
        setToasts((prev) => prev.filter((item) => item.id !== id));
      }, 4800);
      toastTimersRef.current.set(id, timerId);
    },
    [],
  );

  // Clean up all timers on unmount
  useEffect(() => {
    return () => {
      if (streamTimerRef.current !== null) {
        window.clearInterval(streamTimerRef.current);
        streamTimerRef.current = null;
      }
      toastTimersRef.current.forEach((timerId) => window.clearTimeout(timerId));
      toastTimersRef.current.clear();
    };
  }, []);

  // Persist to localStorage safely
  useEffect(() => {
    persistStateSafely(state);
  }, [state]);

  // Sync theme & glassDepth attributes on <html>
  useEffect(() => {
    if (typeof document === 'undefined') return;
    document.documentElement.dataset.theme = state.privacy.theme;
    document.documentElement.dataset.glassDepth = state.privacy.glassDepth;
  }, [state.privacy.theme, state.privacy.glassDepth]);

  // Sync activeView with window.location.hash
  useEffect(() => {
    if (typeof window === 'undefined') return;
    const expectedHash = `#${state.activeView}`;
    if (window.location.hash !== expectedHash) {
      try {
        window.history.replaceState(null, '', expectedHash);
      } catch {
        window.location.hash = expectedHash;
      }
    }
  }, [state.activeView]);

  useEffect(() => {
    if (typeof window === 'undefined') return;
    const handleHashChange = () => {
      const parsed = isValidHashView(window.location.hash);
      if (parsed) {
        setState((prev) =>
          prev.activeView === parsed ? prev : { ...prev, activeView: parsed },
        );
      }
    };
    window.addEventListener('hashchange', handleHashChange);
    return () => window.removeEventListener('hashchange', handleHashChange);
  }, []);

  const navigate = useCallback((view: ViewId) => {
    setState((prev) =>
      prev.activeView === view ? prev : { ...prev, activeView: view },
    );
    if (typeof window !== 'undefined') {
      const targetHash = `#${view}`;
      if (window.location.hash !== targetHash) {
        window.location.hash = targetHash;
      }
      window.scrollTo({ top: 0, behavior: 'auto' });
    }
  }, []);

  const openRunInspector = useCallback(
    (runId: string) => {
      setSelectedRunId(runId);
      navigate('runs');
    },
    [navigate],
  );

  const openVaultEntry = useCallback(
    (entryId: string) => {
      setSelectedVaultEntryId(entryId);
      navigate('vault');
    },
    [navigate],
  );

  const stopStreaming = useCallback(() => {
    if (streamTimerRef.current !== null) {
      window.clearInterval(streamTimerRef.current);
      streamTimerRef.current = null;
    }
    const meta = activeStreamMetaRef.current;
    activeStreamMetaRef.current = null;
    setStreamingSessionId(null);

    if (!meta) return;

    setState((prev) => ({
      ...prev,
      sessions: prev.sessions.map((session) =>
        session.id !== meta.sessionId
          ? session
          : {
              ...session,
              messages: session.messages.map((msg) =>
                msg.id !== meta.messageId
                  ? msg
                  : {
                      ...msg,
                      isStreaming: false,
                      content: msg.content
                        ? `${msg.content}\n\n_(Generation stopped by operator)_`
                        : '_(Generation stopped by operator)_',
                    },
              ),
            },
      ),
      runs: prev.runs.map((run) =>
        run.id !== meta.runId
          ? run
          : {
              ...run,
              status: 'paused',
              steps: run.steps.map((step) =>
                step.status === 'running'
                  ? {
                      ...step,
                      status: 'completed',
                      outputPreview: 'Stream halted cleanly by operator.',
                    }
                  : step,
              ),
            },
      ),
    }));
  }, []);

  const selectSession = useCallback(
    (sessionId: string) => {
      // If switching away from an actively streaming session, keep its stream scoped or finalize safely
      setState((prev) => {
        if (!prev.sessions.some((s) => s.id === sessionId)) return prev;
        return {
          ...prev,
          activeSessionId: sessionId,
        };
      });
    },
    [],
  );

  const createSession = useCallback(
    (title?: string): Session => {
      const loaded = state.models.find((m) => m.status === 'loaded');
      const fallbackModelId = loaded?.id ?? state.models[0]?.id ?? '';
      const newSession: Session = {
        id: createId('sess'),
        title:
          title && title.trim()
            ? title.trim()
            : `Local Session ${state.sessions.length + 1}`,
        updatedAt: new Date().toISOString(),
        modelId: fallbackModelId,
        pinned: false,
        messages: [],
      };
      setState((prev) => ({
        ...prev,
        activeView: 'workspace',
        activeSessionId: newSession.id,
        sessions: [newSession, ...prev.sessions],
      }));
      return newSession;
    },
    [state.models, state.sessions.length],
  );

  const setSessionModel = useCallback((sessionId: string, modelId: string) => {
    setState((prev) => ({
      ...prev,
      sessions: prev.sessions.map((session) =>
        session.id === sessionId ? { ...session, modelId } : session,
      ),
    }));
  }, []);

  const sendPrompt = useCallback(
    (
      sessionId: string,
      rawPrompt: string,
      options: SendPromptOptions,
    ): boolean => {
      const prompt = rawPrompt.trim();
      if (!prompt) return false;
      if (activeStreamMetaRef.current !== null || streamTimerRef.current !== null) {
        pushToast({
          title: 'Generation in progress',
          description: 'Stop or wait for the active stream before sending.',
          tone: 'warning',
        });
        return false;
      }

      const loadedModels = state.models.filter((m) => m.status === 'loaded');
      const targetSession =
        state.sessions.find((s) => s.id === sessionId) ?? state.sessions[0];
      if (!targetSession) return false;

      const requestedModelId = options.modelId ?? targetSession.modelId;
      const chosenModel =
        loadedModels.find((m) => m.id === requestedModelId) ?? loadedModels[0];

      if (!chosenModel) {
        pushToast({
          title: 'No local model loaded',
          description: 'Load a model in Models & Privacy before prompting.',
          tone: 'warning',
        });
        return false;
      }

      const effectiveCapabilities = {
        localMemory: options.capabilities.localMemory,
        fileSandbox: options.capabilities.fileSandbox,
        webGrounding: state.privacy.airGappedMode
          ? false
          : options.capabilities.webGrounding,
      };

      const nowIso = new Date().toISOString();
      const userMsgId = createId('msg-u');
      const assistantMsgId = createId('msg-a');
      const runId = `run-${Math.floor(4100 + Math.random() * 5800)}`;
      const streamId = createId('stream');

      const { text: fullText, matchedVaultTitle } = buildSynthesizedReply(
        prompt,
        chosenModel,
        {
          ...options,
          capabilities: effectiveCapabilities,
        },
        state.vault,
      );

      const userMessage: Message = {
        id: userMsgId,
        role: 'user',
        content: prompt,
        timestamp: nowIso,
        capabilities: effectiveCapabilities,
        attachments: options.attachments,
      };

      const assistantPlaceholder: Message = {
        id: assistantMsgId,
        role: 'assistant',
        content: '',
        timestamp: nowIso,
        modelName: chosenModel.name,
        runId,
        isStreaming: true,
      };

      const shouldUpdateTitle = targetSession.messages.length === 0;
      const derivedTitle = shouldUpdateTitle
        ? formatSafeTitle(prompt, 44, state.privacy.piiRedaction)
        : targetSession.title;
      const runTitle = formatSafeTitle(
        prompt,
        60,
        state.privacy.piiRedaction,
      );

      const newRun: RunRecord = {
        id: runId,
        sessionId: targetSession.id,
        sessionTitle: derivedTitle,
        title: runTitle,
        modelId: chosenModel.id,
        modelName: chosenModel.name,
        status: 'running',
        startedAt: nowIso,
        durationMs: 320,
        tokensPerSec: chosenModel.tokensPerSec,
        totalTokens: Math.max(48, Math.round(fullText.length / 4)),
        steps: [
          ...(effectiveCapabilities.localMemory
            ? [
                {
                  id: createId('step'),
                  name: 'vault.retrieve',
                  summary: matchedVaultTitle
                    ? `Retrieved context from "${matchedVaultTitle}"`
                    : 'Scanned local Vault index',
                  status: 'completed' as const,
                  durationMs: 120,
                  inputPreview: `query="${prompt}"`,
                  outputPreview: matchedVaultTitle ?? '0 exact hits',
                },
              ]
            : []),
          {
            id: createId('step'),
            name: 'model.generate',
            summary: `Streaming tokens via ${chosenModel.name}`,
            status: 'running',
            durationMs: 200,
            inputPreview: `ctx=${chosenModel.contextWindow} quant=${chosenModel.quantization}`,
            outputPreview: 'Decoding response stream…',
          },
        ],
        tracePayload: JSON.stringify(
          {
            runId,
            sessionId: targetSession.id,
            model: chosenModel.name,
            capabilities: effectiveCapabilities,
            promptPreview: state.privacy.piiRedaction
              ? redactPii(prompt)
              : prompt,
          },
          null,
          2,
        ),
      };

      setState((prev) => ({
        ...prev,
        sessions: prev.sessions.map((session) =>
          session.id !== targetSession.id
            ? session
            : {
                ...session,
                title: derivedTitle,
                updatedAt: nowIso,
                modelId: chosenModel.id,
                messages: [...session.messages, userMessage, assistantPlaceholder],
              },
        ),
        runs: [newRun, ...prev.runs],
      }));

      setStreamingSessionId(targetSession.id);
      activeStreamMetaRef.current = {
        streamId,
        sessionId: targetSession.id,
        messageId: assistantMsgId,
        runId,
        fullText,
      };

      const words = fullText.split(/(\s+)/);
      let cursor = 0;

      streamTimerRef.current = window.setInterval(() => {
        const currentMeta = activeStreamMetaRef.current;
        if (!currentMeta || currentMeta.streamId !== streamId) {
          if (streamTimerRef.current !== null) {
            window.clearInterval(streamTimerRef.current);
            streamTimerRef.current = null;
          }
          return;
        }

        if (options.simulateTransientFailure && cursor >= 6) {
          if (streamTimerRef.current !== null) {
            window.clearInterval(streamTimerRef.current);
            streamTimerRef.current = null;
          }
          activeStreamMetaRef.current = null;
          setStreamingSessionId(null);

          setState((prev) => ({
            ...prev,
            sessions: prev.sessions.map((session) =>
              session.id !== currentMeta.sessionId
                ? session
                : {
                    ...session,
                    messages: session.messages.map((msg) =>
                      msg.id !== currentMeta.messageId
                        ? msg
                        : {
                            ...msg,
                            isStreaming: false,
                            errorRecovery: {
                              message:
                                'Local worker reported a transient KV-cache buffer stall.',
                              retryPrompt: prompt,
                            },
                          },
                    ),
                  },
            ),
            runs: prev.runs.map((run) =>
              run.id !== currentMeta.runId
                ? run
                : {
                    ...run,
                    status: 'failed',
                    errorMessage:
                      'Transient local worker stall during token decode. Safe to retry.',
                    steps: run.steps.map((step) =>
                      step.status === 'running'
                        ? {
                            ...step,
                            status: 'failed',
                            outputPreview: 'Transient KV-cache stall',
                          }
                        : step,
                    ),
                  },
            ),
          }));
          return;
        }

        cursor = Math.min(words.length, cursor + 6);
        const partial = words.slice(0, cursor).join('');
        const isDone = cursor >= words.length;

        if (isDone) {
          if (streamTimerRef.current !== null) {
            window.clearInterval(streamTimerRef.current);
            streamTimerRef.current = null;
          }
          activeStreamMetaRef.current = null;
          setStreamingSessionId(null);
        }

        setState((prev) => ({
          ...prev,
          sessions: prev.sessions.map((session) =>
            session.id !== currentMeta.sessionId
              ? session
              : {
                  ...session,
                  messages: session.messages.map((msg) =>
                    msg.id !== currentMeta.messageId
                      ? msg
                      : {
                          ...msg,
                          content: partial,
                          isStreaming: !isDone,
                        },
                  ),
                },
          ),
          runs: isDone
            ? prev.runs.map((run) =>
                run.id !== currentMeta.runId
                  ? run
                  : {
                      ...run,
                      status: 'completed',
                      durationMs: 1180,
                      steps: run.steps.map((step) =>
                        step.status === 'running'
                          ? {
                              ...step,
                              status: 'completed',
                              durationMs: 1060,
                              outputPreview: `Completed ${run.totalTokens} tokens at ${chosenModel.tokensPerSec.toFixed(1)} tok/s`,
                            }
                          : step,
                      ),
                    },
              )
            : prev.runs,
        }));
      }, 45);

      return true;
    },
    [
      pushToast,
      state.models,
      state.privacy.airGappedMode,
      state.privacy.piiRedaction,
      state.sessions,
      state.vault,
    ],
  );

  const retryMessageError = useCallback(
    (sessionId: string, messageId: string) => {
      const targetSession = state.sessions.find((s) => s.id === sessionId);
      const targetMsg = targetSession?.messages.find((m) => m.id === messageId);
      if (!targetSession || !targetMsg?.errorRecovery) return;

      const retryPrompt = targetMsg.errorRecovery.retryPrompt;

      // Remove failed placeholder message and re-submit cleanly
      setState((prev) => ({
        ...prev,
        sessions: prev.sessions.map((session) =>
          session.id !== sessionId
            ? session
            : {
                ...session,
                messages: session.messages.filter((m) => m.id !== messageId),
              },
        ),
      }));

      window.setTimeout(() => {
        sendPrompt(sessionId, retryPrompt, {
          modelId: targetSession.modelId,
          capabilities: {
            localMemory: true,
            fileSandbox: true,
            webGrounding: false,
          },
          simulateTransientFailure: false,
        });
      }, 20);
    },
    [sendPrompt, state.sessions],
  );

  const approveToolStep = useCallback(
    (runId: string, stepId?: string) => {
      setState((prev) => ({
        ...prev,
        runs: prev.runs.map((run) => {
          if (run.id !== runId) return run;
          const nextSteps = run.steps.map((step) => {
            const matches = stepId
              ? step.id === stepId
              : step.status === 'awaiting_approval';
            if (!matches) return step;
            return {
              ...step,
              status: 'completed' as const,
              outputPreview:
                'Approved by operator and executed inside local sandbox.',
            };
          });
          const stillWaiting = nextSteps.some(
            (step) => step.status === 'awaiting_approval',
          );
          return {
            ...run,
            status: stillWaiting ? 'awaiting_approval' : 'completed',
            steps: nextSteps,
          };
        }),
      }));
      pushToast({
        title: `Approved ${runId}`,
        description: 'Tool step executed cleanly inside the local sandbox.',
        tone: 'success',
      });
    },
    [pushToast],
  );

  const denyToolStep = useCallback(
    (runId: string, stepId?: string) => {
      setState((prev) => ({
        ...prev,
        runs: prev.runs.map((run) => {
          if (run.id !== runId) return run;
          const nextSteps = run.steps.map((step) => {
            const matches = stepId
              ? step.id === stepId
              : step.status === 'awaiting_approval';
            if (!matches) return step;
            return {
              ...step,
              status: 'denied' as const,
              outputPreview: 'Denied by operator at local approval gate.',
            };
          });
          return {
            ...run,
            status: 'paused',
            steps: nextSteps,
          };
        }),
      }));
      pushToast({
        title: `Denied step in ${runId}`,
        description: 'Execution paused without mutating sandbox files.',
        tone: 'warning',
      });
    },
    [pushToast],
  );

  const approveRun = useCallback(
    (runId: string) => {
      approveToolStep(runId);
    },
    [approveToolStep],
  );

  const pauseRun = useCallback(
    (runId: string) => {
      setState((prev) => ({
        ...prev,
        runs: prev.runs.map((run) =>
          run.id === runId ? { ...run, status: 'paused' } : run,
        ),
      }));
      pushToast({
        title: `Paused ${runId}`,
        tone: 'info',
      });
    },
    [pushToast],
  );

  const retryRun = useCallback(
    (runId: string) => {
      setState((prev) => ({
        ...prev,
        runs: prev.runs.map((run) => {
          if (run.id !== runId) return run;
          return {
            ...run,
            status: 'completed',
            errorMessage: undefined,
            durationMs: run.durationMs + 410,
            steps: run.steps.map((step) =>
              step.status === 'failed' || step.status === 'denied'
                ? {
                    ...step,
                    status: 'completed',
                    outputPreview:
                      'Recovered cleanly on local retry without external egress.',
                  }
                : step,
            ),
          };
        }),
      }));
      pushToast({
        title: `Retried ${runId}`,
        description: 'Run recovered cleanly and completed.',
        tone: 'success',
      });
    },
    [pushToast],
  );

  const exportRunTrace = useCallback(
    (run: RunRecord) => {
      try {
        const sanitized = buildRedactedTraceObject(
          run,
          state.privacy.piiRedaction,
        );
        const payload = JSON.stringify(sanitized, null, 2);
        const blob = new Blob([payload], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement('a');
        anchor.href = url;
        anchor.download = `${run.id}-trace.json`;
        document.body.appendChild(anchor);
        anchor.click();
        document.body.removeChild(anchor);
        URL.revokeObjectURL(url);
        pushToast({
          title: `Exported ${run.id}-trace.json`,
          description: state.privacy.piiRedaction
            ? 'PII redaction applied before export.'
            : 'Raw local trace exported.',
          tone: 'success',
        });
      } catch {
        pushToast({
          title: 'Trace export unavailable',
          description: 'Browser blocked file download in this environment.',
          tone: 'warning',
        });
      }
    },
    [pushToast, state.privacy.piiRedaction],
  );

  const exportLatestTrace = useCallback(() => {
    const latest = state.runs[0];
    if (!latest) {
      pushToast({
        title: 'No runs available to export',
        tone: 'info',
      });
      return;
    }
    exportRunTrace(latest);
  }, [exportRunTrace, pushToast, state.runs]);

  const createVaultEntry = useCallback(
    (input: CreateVaultEntryInput): VaultEntry => {
      const entry: VaultEntry = {
        id: createId('vault'),
        title: input.title.trim() || 'Untitled Note',
        tag: input.tag,
        pinned: Boolean(input.pinned),
        updatedAt: new Date().toISOString(),
        summary: input.summary.trim() || 'Local Markdown knowledge note.',
        content: input.content,
      };
      setState((prev) => ({
        ...prev,
        vault: [entry, ...prev.vault],
      }));
      pushToast({
        title: 'Saved to Knowledge Vault',
        description: entry.title,
        tone: 'success',
      });
      return entry;
    },
    [pushToast],
  );

  const updateVaultEntry = useCallback(
    (id: string, patch: Partial<Omit<VaultEntry, 'id'>>) => {
      setState((prev) => ({
        ...prev,
        vault: prev.vault.map((entry) =>
          entry.id !== id
            ? entry
            : {
                ...entry,
                ...patch,
                updatedAt: new Date().toISOString(),
              },
        ),
      }));
    },
    [],
  );

  const togglePinVaultEntry = useCallback((id: string) => {
    setState((prev) => ({
      ...prev,
      vault: prev.vault.map((entry) =>
        entry.id === id ? { ...entry, pinned: !entry.pinned } : entry,
      ),
    }));
  }, []);

  const deleteVaultEntry = useCallback(
    (id: string) => {
      const index = state.vault.findIndex((entry) => entry.id === id);
      if (index === -1) return;
      const removed = state.vault[index];
      lastDeletedVaultRef.current = { entry: removed, index };

      setState((prev) => ({
        ...prev,
        vault: prev.vault.filter((entry) => entry.id !== id),
      }));

      pushToast({
        title: 'Deleted Vault entry',
        description: removed.title,
        tone: 'info',
        action: {
          label: 'Undo',
          onAction: () => {
            const snapshot = lastDeletedVaultRef.current;
            if (!snapshot || snapshot.entry.id !== removed.id) return;
            lastDeletedVaultRef.current = null;
            setState((prev) => {
              if (prev.vault.some((e) => e.id === snapshot.entry.id)) {
                return prev;
              }
              const nextVault = [...prev.vault];
              const insertAt = Math.min(snapshot.index, nextVault.length);
              nextVault.splice(insertAt, 0, snapshot.entry);
              return { ...prev, vault: nextVault };
            });
          },
        },
      });
    },
    [pushToast, state.vault],
  );

  const toggleModelLoad = useCallback(
    (modelId: string) => {
      let toastMessage: Omit<ToastItem, 'id'> | null = null;

      setState((prev) => {
        const target = prev.models.find((m) => m.id === modelId);
        if (!target) return prev;

        const isCurrentlyLoaded = target.status === 'loaded';
        let nextModels: LocalModel[];

        if (isCurrentlyLoaded) {
          nextModels = prev.models.map((m) =>
            m.id === modelId ? { ...m, status: 'standby' } : m,
          );
          toastMessage = {
            title: `Unloaded ${target.name}`,
            description: `Freed ${target.vramGb.toFixed(1)} GB VRAM.`,
            tone: 'info',
          };
        } else {
          // Ensure total loaded VRAM stays <= VRAM_BUDGET_GB by shifting other models to standby if needed
          const currentlyLoadedOthers = prev.models.filter(
            (m) => m.status === 'loaded' && m.id !== modelId,
          );
          let projectedVram =
            target.vramGb +
            currentlyLoadedOthers.reduce((sum, m) => sum + m.vramGb, 0);

          const demotedIds = new Set<string>();
          for (let i = currentlyLoadedOthers.length - 1; i >= 0; i -= 1) {
            if (projectedVram <= VRAM_BUDGET_GB + 0.01) break;
            const candidate = currentlyLoadedOthers[i];
            demotedIds.add(candidate.id);
            projectedVram -= candidate.vramGb;
          }

          nextModels = prev.models.map((m) => {
            if (m.id === modelId) return { ...m, status: 'loaded' };
            if (demotedIds.has(m.id)) return { ...m, status: 'standby' };
            return m;
          });

          toastMessage = {
            title: `Loaded ${target.name}`,
            description:
              demotedIds.size > 0
                ? 'Moved co-resident model to standby to stay within 16.0 GB VRAM.'
                : `${target.vramGb.toFixed(1)} GB allocated in unified memory.`,
            tone: 'success',
          };
        }

        const remainingLoaded = nextModels.filter((m) => m.status === 'loaded');
        const fallbackId = remainingLoaded[0]?.id ?? '';

        const nextSessions = prev.sessions.map((session) => {
          const modelStillLoaded = remainingLoaded.some(
            (m) => m.id === session.modelId,
          );
          if (modelStillLoaded) return session;
          return {
            ...session,
            modelId: fallbackId,
          };
        });

        return {
          ...prev,
          models: nextModels,
          sessions: nextSessions,
        };
      });

      if (toastMessage) {
        pushToast(toastMessage);
      }
    },
    [pushToast],
  );

  const updatePrivacy = useCallback(
    (patch: Partial<PrivacySettings>) => {
      setState((prev) => {
        const nextPrivacy = { ...prev.privacy, ...patch };
        let nextSessions = prev.sessions;
        if (nextPrivacy.airGappedMode) {
          nextSessions = prev.sessions.map((session) => ({
            ...session,
            messages: session.messages,
          }));
        }
        return {
          ...prev,
          privacy: nextPrivacy,
          sessions: nextSessions,
        };
      });

      if (typeof patch.airGappedMode === 'boolean') {
        pushToast({
          title: patch.airGappedMode
            ? 'Air-Gapped Mode enabled'
            : 'Air-Gapped Mode disabled',
          description: patch.airGappedMode
            ? 'Web Grounding is now locked off in Workspace.'
            : 'Hybrid Web Grounding may be toggled per prompt.',
          tone: patch.airGappedMode ? 'info' : 'warning',
        });
      }
    },
    [pushToast],
  );

  const toggleTheme = useCallback(() => {
    setState((prev) => ({
      ...prev,
      privacy: {
        ...prev.privacy,
        theme: prev.privacy.theme === 'dark' ? 'light' : 'dark',
      },
    }));
  }, []);

  const resetWorkspaceData = useCallback(() => {
    stopStreaming();
    setSelectedRunId(null);
    setSelectedVaultEntryId(null);
    const fresh = createSeedState();
    try {
      if (typeof window !== 'undefined' && window.localStorage) {
        window.localStorage.removeItem(STORAGE_KEY);
      }
    } catch {
      // Ignore storage access errors
    }
    setState(fresh);
    pushToast({
      title: 'Workspace reset to clean baseline',
      description: 'Restored default sessions, runs, vault notes, and models.',
      tone: 'info',
    });
  }, [pushToast, stopStreaming]);

  const activeSession = useMemo(() => {
    return (
      state.sessions.find((s) => s.id === state.activeSessionId) ??
      state.sessions[0]
    );
  }, [state.activeSessionId, state.sessions]);

  const loadedModels = useMemo(
    () => state.models.filter((m) => m.status === 'loaded'),
    [state.models],
  );

  const activeModel = useMemo(() => {
    if (!activeSession) return loadedModels[0] ?? null;
    return (
      loadedModels.find((m) => m.id === activeSession.modelId) ??
      loadedModels[0] ??
      null
    );
  }, [activeSession, loadedModels]);

  const value: StudioContextValue = useMemo(
    () => ({
      state,
      activeView: state.activeView,
      activeSession,
      loadedModels,
      activeModel,
      isStreaming: streamingSessionId !== null,
      streamingSessionId,
      toasts,
      commandPaletteOpen,
      setCommandPaletteOpen,
      selectedRunId,
      setSelectedRunId,
      openRunInspector,
      selectedVaultEntryId,
      setSelectedVaultEntryId,
      openVaultEntry,
      navigate,
      selectSession,
      createSession,
      setSessionModel,
      sendPrompt,
      stopStreaming,
      retryMessageError,
      approveToolStep,
      denyToolStep,
      approveRun,
      pauseRun,
      retryRun,
      exportRunTrace,
      exportLatestTrace,
      createVaultEntry,
      updateVaultEntry,
      togglePinVaultEntry,
      deleteVaultEntry,
      toggleModelLoad,
      updatePrivacy,
      toggleTheme,
      resetWorkspaceData,
      pushToast,
      dismissToast,
    }),
    [
      state,
      activeSession,
      loadedModels,
      activeModel,
      streamingSessionId,
      toasts,
      commandPaletteOpen,
      selectedRunId,
      openRunInspector,
      selectedVaultEntryId,
      openVaultEntry,
      navigate,
      selectSession,
      createSession,
      setSessionModel,
      sendPrompt,
      stopStreaming,
      retryMessageError,
      approveToolStep,
      denyToolStep,
      approveRun,
      pauseRun,
      retryRun,
      exportRunTrace,
      exportLatestTrace,
      createVaultEntry,
      updateVaultEntry,
      togglePinVaultEntry,
      deleteVaultEntry,
      toggleModelLoad,
      updatePrivacy,
      toggleTheme,
      resetWorkspaceData,
      pushToast,
      dismissToast,
    ],
  );

  return (
    <StudioContext.Provider value={value}>{children}</StudioContext.Provider>
  );
}

export function useStudioStore(): StudioContextValue {
  const ctx = useContext(StudioContext);
  if (!ctx) {
    throw new Error('useStudioStore must be used inside StudioProvider');
  }
  return ctx;
}
