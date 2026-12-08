export type ThemeMode = 'dark' | 'light';
export type GlassDepth = 'subtle' | 'balanced' | 'deep';
export type RoutingPolicy =
  | 'local_only'
  | 'balanced'
  | 'nvidia_only'
  | 'selected_model'
  | 'custom_chain';

export type HarnessMode =
  | 'agent'
  | 'chat'
  | 'durable_execute'
  | 'durable_plan';

export type InspectorTab = 'diff' | 'files' | 'trace';

export interface BackendModel {
  id: string;
  name?: string;
  provider?: string;
  type?: string;
  cost?: string;
  context?: string;
  context_window?: number;
  specialty?: string | null;
  chat_selectable?: boolean;
  discovery?: string;
}

export interface BackendSettings {
  settingRoutingPolicy?: RoutingPolicy;
  settingBaseOllama?: string;
  settingBaseNvidia?: string;
  settingBaseOpenai?: string;
  settingBaseAnthropic?: string;
  settingBaseCustom?: string;
  configuredCredentials?: Record<string, boolean>;
  [key: string]: unknown;
}

export interface PendingCommand {
  id: string;
  command: string;
  reason?: string;
  status?: 'pending' | 'approved' | 'rejected' | 'completed' | 'failed';
  execution_result?: {
    stdout?: string;
    stderr?: string;
    exit_code?: number;
    security_rejected?: boolean;
  };
}

export interface ChatCapabilities {
  webSearch: boolean;
  terminal: boolean;
  deepResearch: boolean;
  autoApprove: boolean;
  allowWorkspaceContext: boolean;
  promptEngineer: boolean;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  modelId?: string;
  draftLogs?: string[];
  isStreaming?: boolean;
  error?: string;
  pendingCommand?: PendingCommand | null;
  attachedFiles?: string[];
  mode?: HarnessMode;
  runId?: string;
}

export interface ChatThread {
  id: string;
  kind: 'chat' | 'durable_run' | 'legacy';
  title: string;
  updatedAt: string;
  modelId: string;
  mode: HarnessMode;
  messages: ChatMessage[];
  attachedFiles: string[];
  runId?: string;
  legacyHtml?: string;
}

export interface RunAction {
  id: string;
  tool: string;
  arguments?: Record<string, unknown>;
  approved?: boolean;
}

export interface RunObservation {
  action_id: string;
  tool: string;
  output?: Record<string, unknown>;
}

export interface RunAttemptMeta {
  model?: string;
  streaming?: boolean;
  outcome?: string;
  started_at?: number;
  ended_at?: number;
}

export interface RunSnapshot {
  id: string;
  goal: string;
  model?: string;
  active_model?: string;
  mode?: 'execute' | 'plan';
  state: string;
  routing_policy?: RoutingPolicy;
  fallback_models?: string[];
  allow_workspace_content?: boolean;
  allow_provider_reasoning?: boolean;
  model_calls?: number;
  max_model_calls?: number;
  tool_calls?: number;
  max_tool_calls?: number;
  elapsed_seconds?: number;
  max_seconds?: number;
  retry_not_before?: number;
  pending_action?: RunAction | null;
  in_flight?: RunAction | null;
  blocker?: string | null;
  final_response?: string | null;
  last_usage?: Record<string, unknown> | null;
  updated_at?: number;
  active_attempt?: string | null;
  attempts?: Record<string, RunAttemptMeta>;
  observations?: RunObservation[];
  workspace_files?: Array<string | RunWorkspaceFileRef>;
  source_run_id?: string | null;
  parent_id?: string | null;
  child_ids?: string[];
  has_plan?: boolean;
  completion_verified?: boolean;
  completion_basis?: string | null;
}

export interface RunWorkspaceFileRef {
  path: string;
  sha256?: string;
  total_characters?: number;
  truncated?: boolean;
}

export interface RunEvent {
  id: number;
  run_id: string;
  type: string;
  payload: Record<string, unknown>;
  created_at?: number;
}

export interface ProjectedToolStep {
  id: string;
  name: string;
  status: 'requested' | 'running' | 'completed' | 'verified' | 'failed';
  arguments?: Record<string, unknown>;
  output?: Record<string, unknown>;
  startedAt?: number;
  endedAt?: number;
  duration?: number;
}

export interface ProjectedAttempt {
  id: string;
  model: string;
  outcome: string;
  answer: string;
  reasoning: string;
  nextIndex: number;
  pending: Map<number, { kind: string; text: string }>;
  streaming: boolean;
  classification?: string;
}

export interface ProjectedRunState {
  run: RunSnapshot;
  cursor: number;
  attempts: Map<string, ProjectedAttempt>;
  tools: Map<string, ProjectedToolStep>;
  currentAttempt: string | null;
  phase: string;
  connection: 'Connecting' | 'Connected' | 'Reconnecting' | 'Up to date' | 'Unavailable';
  snapshotAt: number;
  liveAt: number;
}

export interface WorkspaceEntry {
  name: string;
  directory: boolean;
}

export interface WorkspaceDirectory {
  path: string;
  parent: string | null;
  entries: WorkspaceEntry[];
}

export interface WorkspaceEvidenceFile {
  path: string;
  content: string;
  sha256?: string;
  truncated?: boolean;
}

export interface GitStatusData {
  status: string;
  branch: string;
  error?: string;
}

export interface ToastItem {
  id: string;
  title: string;
  description?: string;
  tone: 'info' | 'success' | 'warning' | 'danger';
  actionLabel?: string;
  onAction?: () => void;
}
