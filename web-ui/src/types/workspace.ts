export type ViewId = 'workspace' | 'runs' | 'vault' | 'models';

export type ThemeMode = 'dark' | 'light';

export type GlassDepth = 'subtle' | 'balanced' | 'deep';

export type AuditRetention = 'session' | '7d' | '30d';

export type RunStatus =
  | 'running'
  | 'awaiting_approval'
  | 'completed'
  | 'failed'
  | 'paused';

export type ToolStepStatus =
  | 'pending'
  | 'awaiting_approval'
  | 'running'
  | 'completed'
  | 'denied'
  | 'failed';

export interface ToolStep {
  id: string;
  name: string;
  summary: string;
  status: ToolStepStatus;
  durationMs: number;
  requiresApproval?: boolean;
  inputPreview?: string;
  outputPreview?: string;
}

export interface RunRecord {
  id: string;
  sessionId: string;
  sessionTitle: string;
  title: string;
  modelId: string;
  modelName: string;
  status: RunStatus;
  startedAt: string;
  durationMs: number;
  tokensPerSec: number;
  totalTokens: number;
  steps: ToolStep[];
  tracePayload: string;
  errorMessage?: string;
}

export interface MessageCapabilities {
  localMemory: boolean;
  fileSandbox: boolean;
  webGrounding: boolean;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  modelName?: string;
  runId?: string;
  attachments?: string[];
  capabilities?: MessageCapabilities;
  isStreaming?: boolean;
  errorRecovery?: {
    message: string;
    retryPrompt: string;
  };
}

export interface Session {
  id: string;
  title: string;
  updatedAt: string;
  modelId: string;
  pinned?: boolean;
  messages: Message[];
}

export type VaultTag = 'Architecture' | 'Prompts' | 'Research' | 'Policies';

export interface VaultEntry {
  id: string;
  title: string;
  tag: VaultTag;
  pinned: boolean;
  updatedAt: string;
  summary: string;
  content: string;
}

export type ModelStatus = 'loaded' | 'standby' | 'available';

export interface LocalModel {
  id: string;
  name: string;
  family: string;
  quantization: string;
  vramGb: number;
  contextWindow: number;
  tokensPerSec: number;
  status: ModelStatus;
  description: string;
}

export interface PrivacySettings {
  airGappedMode: boolean;
  piiRedaction: boolean;
  auditRetention: AuditRetention;
  theme: ThemeMode;
  glassDepth: GlassDepth;
}

export type ToastTone = 'info' | 'success' | 'warning' | 'danger';

export interface ToastAction {
  label: string;
  onAction: () => void;
}

export interface ToastItem {
  id: string;
  title: string;
  description?: string;
  tone: ToastTone;
  action?: ToastAction;
}

export interface StudioState {
  activeView: ViewId;
  activeSessionId: string;
  sessions: Session[];
  runs: RunRecord[];
  vault: VaultEntry[];
  models: LocalModel[];
  privacy: PrivacySettings;
}

export interface SendPromptOptions {
  modelId?: string;
  capabilities: MessageCapabilities;
  attachments?: string[];
  simulateTransientFailure?: boolean;
}
