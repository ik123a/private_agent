import type {
  BackendModel,
  BackendSettings,
  GitStatusData,
  PendingCommand,
  RoutingPolicy,
  RunEvent,
  RunSnapshot,
  WorkspaceDirectory,
  WorkspaceEvidenceFile,
} from '../types/harness';

let sessionPromise: Promise<void> | null = null;
let authBearerToken = '';

export function setAuthBearerToken(token: string): void {
  authBearerToken = token.trim();
  sessionPromise = null;
}

export function resetSession(): void {
  sessionPromise = null;
}

async function rawFetch(
  input: string,
  init: RequestInit = {},
): Promise<Response> {
  const headers = new Headers(init.headers);
  if (authBearerToken && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${authBearerToken}`);
  }
  return fetch(input, {
    ...init,
    headers,
    credentials: 'same-origin',
  });
}

export async function ensureSession(): Promise<void> {
  if (sessionPromise) return sessionPromise;
  sessionPromise = (async () => {
    const res = await rawFetch('/api/session', { method: 'POST' });
    if (res.status === 401) {
      throw new Error('API_TOKEN_REQUIRED');
    }
    if (!res.ok) {
      throw new Error(`Session bootstrap failed (HTTP ${res.status})`);
    }
  })();
  try {
    await sessionPromise;
  } catch (err) {
    sessionPromise = null;
    throw err;
  }
}

async function apiJson<T>(path: string, init: RequestInit = {}): Promise<T> {
  await ensureSession();
  const headers = new Headers(init.headers);
  if (init.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  const res = await rawFetch(path, { ...init, headers });
  let data: unknown = null;
  const text = await res.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }
  if (!res.ok) {
    const msg =
      data &&
      typeof data === 'object' &&
      ('detail' in data || 'error' in data)
        ? String(
            (data as { detail?: unknown; error?: unknown }).detail ??
              (data as { error?: unknown }).error,
          )
        : `HTTP ${res.status}`;
    throw new Error(msg);
  }
  return data as T;
}

export async function checkBackendHealth(): Promise<{
  status: string;
  version?: string;
}> {
  const res = await rawFetch('/health');
  if (!res.ok) throw new Error(`Health check failed (HTTP ${res.status})`);
  return (await res.json()) as { status: string; version?: string };
}

export async function fetchModels(): Promise<BackendModel[]> {
  const data = await apiJson<{ models?: BackendModel[] }>('/api/models');
  return Array.isArray(data?.models) ? data.models : [];
}

export async function fetchSettings(): Promise<BackendSettings> {
  return apiJson<BackendSettings>('/api/settings');
}

export async function saveSettings(
  patch: Record<string, unknown>,
): Promise<{ status: string }> {
  return apiJson<{ status: string }>('/api/settings', {
    method: 'POST',
    body: JSON.stringify(patch),
  });
}

export interface LegacyConversationItem {
  id: string;
  title?: string;
  html?: string;
  timestamp?: string | number;
}

export async function fetchLegacyConversations(): Promise<
  LegacyConversationItem[]
> {
  const data = await apiJson<LegacyConversationItem[]>('/api/conversations');
  return Array.isArray(data) ? data : [];
}

export interface ChatStreamHandlers {
  onDraft?: (draft: string) => void;
  onDone?: (payload: {
    draft?: string;
    final_response?: string;
    pending_command?: PendingCommand | null;
    error?: string;
  }) => void;
}

export async function streamChat(
  params: {
    message: string;
    model: string;
    mode: 'agent' | 'chat';
    web_search: boolean;
    terminal: boolean;
    deep_research: boolean;
    auto_approve: boolean;
    prompt_engineer: boolean;
    allow_private_context: boolean;
    history: Array<{ role: string; content: string }>;
  },
  handlers: ChatStreamHandlers,
  signal?: AbortSignal,
): Promise<void> {
  await ensureSession();
  const res = await rawFetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
    signal,
  });

  if (!res.ok) {
    let errMsg = `Chat request failed (HTTP ${res.status})`;
    try {
      const data = (await res.json()) as { detail?: string; error?: string };
      errMsg = data.detail || data.error || errMsg;
    } catch {
      // ignore json parse error
    }
    throw new Error(errMsg);
  }

  if (!res.body) {
    throw new Error('Response stream unavailable.');
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';
  let lastDraft = '';
  let finished = false;

  const processLine = (line: string): boolean => {
    const trimmed = line.trim();
    if (!trimmed.startsWith('data:')) return false;
    const rawJson = trimmed.slice(5).trim();
    if (!rawJson) return false;
    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(rawJson) as Record<string, unknown>;
    } catch {
      return false;
    }

    if (typeof parsed.draft === 'string' && !parsed.done) {
      lastDraft = parsed.draft;
      handlers.onDraft?.(parsed.draft);
    }

    if (parsed.done) {
      finished = true;
      handlers.onDone?.({
        draft: typeof parsed.draft === 'string' ? parsed.draft : undefined,
        final_response:
          typeof parsed.final_response === 'string'
            ? parsed.final_response
            : undefined,
        pending_command:
          (parsed.pending_command as PendingCommand | null | undefined) ?? null,
        error: typeof parsed.error === 'string' ? parsed.error : undefined,
      });
      return true;
    }
    return false;
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() ?? '';

    for (const line of lines) {
      if (processLine(line)) return;
    }
  }

  buffer += decoder.decode();
  if (buffer.trim() && processLine(buffer)) return;

  if (!finished) {
    handlers.onDone?.({
      draft: lastDraft || undefined,
      error: 'Response stream ended unexpectedly before completion.',
    });
  }
}

export async function approveChatCommand(
  commandId: string,
  autoApprove = false,
): Promise<{
  command: PendingCommand;
  execution_result: {
    stdout?: string;
    stderr?: string;
    exit_code?: number;
    security_rejected?: boolean;
  };
  updated_response?: {
    draft?: string;
    final_response?: string;
    pending_command?: PendingCommand | null;
  } | null;
}> {
  return apiJson(
    `/api/commands/${encodeURIComponent(commandId)}/approve?auto_approve=${
      autoApprove ? 'true' : 'false'
    }`,
    { method: 'POST' },
  );
}

export async function rejectChatCommand(
  commandId: string,
): Promise<{ command: PendingCommand }> {
  return apiJson(`/api/commands/${encodeURIComponent(commandId)}/reject`, {
    method: 'POST',
  });
}

export async function listRuns(summary = true): Promise<RunSnapshot[]> {
  const data = await apiJson<{ runs?: RunSnapshot[] }>(
    `/api/runs?summary=${summary ? 'true' : 'false'}`,
  );
  return Array.isArray(data?.runs) ? data.runs : [];
}

export async function getRun(runId: string): Promise<RunSnapshot> {
  return apiJson<RunSnapshot>(`/api/runs/${encodeURIComponent(runId)}`);
}

export async function getRunEvents(
  runId: string,
  after = 0,
): Promise<RunEvent[]> {
  const data = await apiJson<{ events?: RunEvent[] }>(
    `/api/runs/${encodeURIComponent(runId)}/events?after=${after}`,
  );
  return Array.isArray(data?.events) ? data.events : [];
}

export async function createRun(payload: {
  goal: string;
  model: string;
  mode: 'execute' | 'plan';
  workspace_files?: string[];
  routing_policy?: RoutingPolicy;
  allow_workspace_content?: boolean;
  allow_provider_reasoning?: boolean;
  max_model_calls?: number;
}): Promise<RunSnapshot> {
  return apiJson<RunSnapshot>('/api/runs', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function approveRunAction(
  runId: string,
  actionId: string,
  approved: boolean,
): Promise<RunSnapshot> {
  return apiJson<RunSnapshot>(
    `/api/runs/${encodeURIComponent(runId)}/approval`,
    {
      method: 'POST',
      body: JSON.stringify({ approved, action_id: actionId }),
    },
  );
}

export async function controlRun(
  runId: string,
  operation: 'pause' | 'resume' | 'cancel' | 'start',
): Promise<RunSnapshot> {
  return apiJson<RunSnapshot>(
    `/api/runs/${encodeURIComponent(runId)}/${operation}`,
    { method: 'POST' },
  );
}

export async function fetchRunTools(): Promise<{
  tools: unknown[];
  workspace: string;
}> {
  return apiJson('/api/runs/tools');
}

export async function fetchWorkspaceFiles(
  path = '.',
): Promise<WorkspaceDirectory> {
  return apiJson<WorkspaceDirectory>(
    `/api/runs/workspace-files?path=${encodeURIComponent(path)}`,
  );
}

export async function fetchWorkspaceFileContent(
  path: string,
  limit = 6000,
): Promise<{
  content: string;
  total_characters?: number;
  truncated?: boolean;
}> {
  return apiJson(
    `/api/hermes/workspace/file?path=${encodeURIComponent(path)}&offset=0&limit=${limit}`,
  );
}

export async function fetchRunWorkspaceEvidence(
  runId: string,
): Promise<{ run_id: string; files: WorkspaceEvidenceFile[] }> {
  return apiJson(
    `/api/runs/${encodeURIComponent(runId)}/workspace-evidence`,
  );
}

export async function fetchRunChildren(
  runId: string,
): Promise<{ children?: RunSnapshot[] }> {
  return apiJson(`/api/runs/${encodeURIComponent(runId)}/children`);
}

export async function fetchGitStatus(): Promise<GitStatusData> {
  return apiJson<GitStatusData>('/api/git/status');
}

export async function fetchGitDiff(): Promise<{ diff: string; error?: string }> {
  return apiJson<{ diff: string; error?: string }>('/api/git/diff');
}

export async function runSlashCommand(params: {
  command: string;
  model: string;
  allow_private_context: boolean;
  history: Array<{ role: string; content: string }>;
}): Promise<Record<string, unknown>> {
  return apiJson('/api/hermes/slash', {
    method: 'POST',
    body: JSON.stringify(params),
  });
}
