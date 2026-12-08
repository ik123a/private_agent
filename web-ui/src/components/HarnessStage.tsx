import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  Bot,
  Check,
  ChevronDown,
  ChevronRight,
  Cpu,
  FileCode2,
  FolderOpen,
  Globe,
  Menu,
  PanelRight,
  Paperclip,
  Pause,
  Play,
  RefreshCw,
  Send,
  Settings,
  ShieldAlert,
  Sparkles,
  Square,
  Terminal,
  User,
  Wrench,
  X,
} from 'lucide-react';
import {
  extractWorkspaceFilePaths,
  useHarnessStore,
} from '../state/useHarnessStore';
import type { ChatMessage, HarnessMode } from '../types/harness';
import {
  MarkdownContent,
  splitThinkBlocks,
  stripHtmlToSafeText,
} from '../utils/markdown';
import { GlassSurface } from './GlassSurface';
import { StatusPill } from './StatusPill';

const MODE_OPTIONS: { id: HarnessMode; label: string; hint: string }[] = [
  { id: 'agent', label: 'Agent', hint: 'Multi-step tool & terminal harness' },
  { id: 'chat', label: 'Chat', hint: 'Fast single-turn conversation' },
  {
    id: 'durable_execute',
    label: 'Task Run',
    hint: 'Durable background run with SSE & diffs',
  },
  { id: 'durable_plan', label: 'Plan', hint: 'Inspect files & draft plan first' },
];

const STARTER_TASKS = [
  {
    title: 'Inspect git changes & code quality',
    prompt: 'Review our recent git status and summarize any pending changes or risks.',
    mode: 'agent' as HarnessMode,
  },
  {
    title: 'Plan a new harness feature',
    prompt: 'Inspect the project layout and propose a concise implementation plan.',
    mode: 'durable_plan' as HarnessMode,
  },
  {
    title: 'Run a local workspace diagnostic',
    prompt: '/status',
    mode: 'agent' as HarnessMode,
  },
  {
    title: 'Draft a durable execution task',
    prompt: 'Analyze backend/api/main.py routes and verify tool registry boundaries.',
    mode: 'durable_execute' as HarnessMode,
  },
];

function formatTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

export function HarnessStage({
  onOpenMobileNav,
}: {
  onOpenMobileNav: () => void;
}) {
  const {
    backendStatus,
    backendError,
    models,
    activeThread,
    activeRunProjection,
    selectedModelId,
    capabilities,
    inspectorOpen,
    gitStatus,
    isStreaming,
    setInspectorOpen,
    setInspectorTab,
    setSettingsOpen,
    setSelectedModelId,
    setThreadMode,
    updateCapabilities,
    detachWorkspaceFile,
    sendPrompt,
    stopGeneration,
    approveCommand,
    rejectCommand,
    decideRunApproval,
    sendRunControl,
    refreshBackendState,
  } = useHarnessStore();

  const [prompt, setPrompt] = useState('');
  const [expandedDrafts, setExpandedDrafts] = useState<Record<string, boolean>>(
    {},
  );
  const streamEndRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  const chatSelectableModels = useMemo(() => {
    const usable = models.filter((m) => m.chat_selectable !== false);
    return usable.length > 0 ? usable : models;
  }, [models]);

  const modifiedCount = useMemo(() => {
    if (!gitStatus.status) return 0;
    return gitStatus.status
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean).length;
  }, [gitStatus.status]);

  useEffect(() => {
    streamEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [
    activeThread.id,
    activeThread.messages.length,
    activeRunProjection?.run.state,
    activeRunProjection?.tools.size,
  ]);

  const handleSubmit = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (isStreaming) {
      stopGeneration();
      return;
    }
    const text = prompt.trim();
    if (!text) return;
    setPrompt('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
    const ok = await sendPrompt(text);
    if (!ok) {
      setPrompt((cur) => cur || text);
    }
  };

  const renderMessage = (msg: ChatMessage) => {
    const isUser = msg.role === 'user';
    const { reasoning, answer } = splitThinkBlocks(msg.content);
    const hasDrafts = Boolean(msg.draftLogs && msg.draftLogs.length > 0);
    const draftOpen = expandedDrafts[msg.id] ?? Boolean(msg.isStreaming);

    return (
      <article
        key={msg.id}
        className={`codex-msg ${
          isUser ? 'codex-msg--user' : 'codex-msg--assistant'
        }`}
      >
        <div className="codex-msg__head">
          <div className="codex-msg__who">
            <span className="codex-msg__avatar" aria-hidden="true">
              {isUser ? <User size={14} /> : <Bot size={14} />}
            </span>
            <span className="codex-msg__author">
              {isUser
                ? 'You'
                : msg.modelId?.split('/').pop() || 'Private Agent'}
            </span>
            {msg.isStreaming ? <StatusPill status="running" labelOverride="Working" /> : null}
          </div>
          <span className="codex-msg__time mono">{formatTime(msg.timestamp)}</span>
        </div>

        {isUser && msg.attachedFiles && msg.attachedFiles.length > 0 ? (
          <div className="codex-msg__files">
            {msg.attachedFiles.map((file) => (
              <span key={file} className="codex-file-chip mono">
                <Paperclip size={11} aria-hidden="true" />
                <span>{file}</span>
              </span>
            ))}
          </div>
        ) : null}

        {!isUser && (hasDrafts || reasoning) ? (
          <div className="codex-activity-box glass-surface glass-1">
            <button
              type="button"
              className="codex-activity-box__toggle"
              aria-expanded={draftOpen}
              onClick={() =>
                setExpandedDrafts((prev) => ({
                  ...prev,
                  [msg.id]: !draftOpen,
                }))
              }
            >
              {draftOpen ? (
                <ChevronDown size={14} aria-hidden="true" />
              ) : (
                <ChevronRight size={14} aria-hidden="true" />
              )}
              <Wrench size={13} aria-hidden="true" />
              <span>
                Agent Execution Trace
                {msg.draftLogs ? ` (${msg.draftLogs.length})` : ''}
              </span>
            </button>
            {draftOpen ? (
              <div className="codex-activity-box__body">
                {msg.draftLogs?.map((line, i) => (
                  <div key={i} className="codex-activity-step mono">
                    {line}
                  </div>
                ))}
                {reasoning ? (
                  <div className="codex-activity-thought">
                    <MarkdownContent content={reasoning} />
                  </div>
                ) : null}
              </div>
            ) : null}
          </div>
        ) : null}

        {msg.error ? (
          <div className="codex-error-box" role="alert">
            <AlertTriangle size={15} aria-hidden="true" />
            <span>{msg.error}</span>
          </div>
        ) : null}

        {answer ? (
          <div className="codex-msg__body prose-measure">
            <MarkdownContent content={answer} />
          </div>
        ) : msg.isStreaming ? (
          <p className="codex-msg__pending">
            Streaming harness response…
          </p>
        ) : null}

        {msg.pendingCommand ? (
          <GlassSurface tier={2} className="codex-approval-card">
            <div className="codex-approval-card__head">
              <div className="codex-approval-card__title">
                <Terminal size={15} aria-hidden="true" />
                <span>Terminal Command Approval</span>
              </div>
              <StatusPill
                status={msg.pendingCommand.status ?? 'awaiting_approval'}
              />
            </div>

            {msg.pendingCommand.reason ? (
              <p className="codex-approval-card__reason">
                {msg.pendingCommand.reason}
              </p>
            ) : null}

            <pre className="codex-approval-card__cmd">
              <code>{msg.pendingCommand.command}</code>
            </pre>

            {(!msg.pendingCommand.status ||
              msg.pendingCommand.status === 'pending') ? (
              <div className="codex-approval-card__actions">
                <button
                  type="button"
                  className="btn-primary btn-sm"
                  onClick={() =>
                    void approveCommand(msg.id, msg.pendingCommand!.id)
                  }
                >
                  <Check size={14} aria-hidden="true" />
                  <span>Approve &amp; Run</span>
                </button>
                <button
                  type="button"
                  className="btn-danger btn-sm"
                  onClick={() =>
                    void rejectCommand(msg.id, msg.pendingCommand!.id)
                  }
                >
                  <X size={14} aria-hidden="true" />
                  <span>Reject</span>
                </button>
              </div>
            ) : null}

            {msg.pendingCommand.execution_result ? (
              <div className="codex-approval-card__output">
                <div className="codex-approval-card__exit mono">
                  exit code:{' '}
                  {msg.pendingCommand.execution_result.exit_code ?? 0}
                </div>
                {msg.pendingCommand.execution_result.stdout ? (
                  <pre>
                    <code>{msg.pendingCommand.execution_result.stdout}</code>
                  </pre>
                ) : null}
                {msg.pendingCommand.execution_result.stderr ? (
                  <pre className="codex-stderr">
                    <code>{msg.pendingCommand.execution_result.stderr}</code>
                  </pre>
                ) : null}
              </div>
            ) : null}
          </GlassSurface>
        ) : null}
      </article>
    );
  };

  const renderDurableRunStream = () => {
    if (!activeRunProjection) {
      return (
        <div className="codex-msg">
          <p className="codex-msg__pending">Loading durable run snapshot…</p>
        </div>
      );
    }

    const { run, attempts, tools, phase } = activeRunProjection;
    const attemptList = [...attempts.values()];
    const toolList = [...tools.values()];
    const isActive = ['QUEUED', 'PLANNING', 'RUNNING', 'VERIFYING', 'RECOVERING'].includes(
      run.state,
    );
    const isPausedOrBlocked = [
      'PAUSED',
      'BLOCKED',
      'WAITING_FOR_EXTERNAL_RESOURCE',
    ].includes(run.state);

    return (
      <div className="codex-run-stream">
        {/* User Goal Card */}
        <article className="codex-msg codex-msg--user">
          <div className="codex-msg__head">
            <div className="codex-msg__who">
              <span className="codex-msg__avatar" aria-hidden="true">
                <User size={14} />
              </span>
              <span className="codex-msg__author">Task Goal</span>
              <span className="codex-mode-badge mono">
                {run.mode === 'plan' ? 'plan' : 'execute'}
              </span>
            </div>
            <StatusPill status={run.state} labelOverride={phase} />
          </div>
          {extractWorkspaceFilePaths(run.workspace_files).length > 0 ? (
            <div className="codex-msg__files">
              {extractWorkspaceFilePaths(run.workspace_files).map((filePath) => (
                <span key={filePath} className="codex-file-chip mono">
                  <Paperclip size={11} aria-hidden="true" />
                  <span>{filePath}</span>
                </span>
              ))}
            </div>
          ) : null}
          <div className="codex-msg__body prose-measure">
            <MarkdownContent content={run.goal} />
          </div>
        </article>

        {/* Execution Controls & Tool Steps */}
        <GlassSurface tier={2} className="codex-run-card">
          <div className="codex-run-card__head">
            <div className="codex-run-card__meta">
              <span className="mono">{run.id.slice(0, 8)}</span>
              <span>·</span>
              <span className="mono">
                {run.active_model || run.model || 'local'}
              </span>
              <span>·</span>
              <span className="mono">
                calls {run.model_calls ?? 0}/{run.max_model_calls ?? 12}
              </span>
            </div>

            <div className="codex-run-card__controls">
              {isActive ? (
                <button
                  type="button"
                  className="btn-ghost btn-sm"
                  onClick={() => void sendRunControl(run.id, 'pause')}
                >
                  <Pause size={13} aria-hidden="true" />
                  <span>Pause</span>
                </button>
              ) : null}
              {isPausedOrBlocked ? (
                <button
                  type="button"
                  className="btn-primary btn-sm"
                  onClick={() => void sendRunControl(run.id, 'resume')}
                >
                  <Play size={13} aria-hidden="true" />
                  <span>Resume</span>
                </button>
              ) : null}
              {isActive ||
              isPausedOrBlocked ||
              run.state === 'WAITING_FOR_APPROVAL' ? (
                <button
                  type="button"
                  className="btn-danger btn-sm"
                  onClick={() => void sendRunControl(run.id, 'cancel')}
                >
                  <Square size={13} aria-hidden="true" />
                  <span>Cancel</span>
                </button>
              ) : null}
              <button
                type="button"
                className="btn-ghost btn-sm"
                onClick={() => setInspectorTab('trace')}
              >
                Inspect Trace
              </button>
            </div>
          </div>

          {run.blocker ? (
            <div className="codex-error-box" role="alert">
              <AlertTriangle size={14} aria-hidden="true" />
              <span>{run.blocker}</span>
            </div>
          ) : null}

          {/* Tool Executions */}
          {toolList.length > 0 ? (
            <div className="codex-tool-list">
              {toolList.map((tool) => (
                <div key={tool.id} className="codex-tool-row">
                  <div className="codex-tool-row__top">
                    <span className="codex-tool-row__name mono">
                      <Wrench size={13} aria-hidden="true" />
                      {tool.name}
                    </span>
                    <StatusPill status={tool.status} />
                  </div>
                  {tool.arguments ? (
                    <pre className="codex-tool-row__pre">
                      <code>{JSON.stringify(tool.arguments, null, 2)}</code>
                    </pre>
                  ) : null}
                  {tool.output ? (
                    <pre className="codex-tool-row__pre">
                      <code>{JSON.stringify(tool.output, null, 2)}</code>
                    </pre>
                  ) : null}
                </div>
              ))}
            </div>
          ) : null}

          {/* Pending Human Approval Gate */}
          {run.state === 'WAITING_FOR_APPROVAL' && run.pending_action ? (
            <div className="codex-approval-gate">
              <div className="codex-approval-gate__note">
                <ShieldAlert size={15} aria-hidden="true" />
                <span>
                  Approval required for tool{' '}
                  <code className="mono">{run.pending_action.tool}</code>
                </span>
              </div>
              <div className="codex-approval-card__actions">
                <button
                  type="button"
                  className="btn-primary btn-sm"
                  onClick={() =>
                    void decideRunApproval(
                      run.id,
                      run.pending_action!.id,
                      true,
                    )
                  }
                >
                  <Check size={14} aria-hidden="true" />
                  <span>Approve Tool</span>
                </button>
                <button
                  type="button"
                  className="btn-danger btn-sm"
                  onClick={() =>
                    void decideRunApproval(
                      run.id,
                      run.pending_action!.id,
                      false,
                    )
                  }
                >
                  <X size={14} aria-hidden="true" />
                  <span>Deny</span>
                </button>
              </div>
            </div>
          ) : null}
        </GlassSurface>

        {/* Model Output / Live Streamed Answer */}
        {(run.final_response ||
          attemptList.some((a) => a.answer || a.reasoning)) ? (
          <article className="codex-msg codex-msg--assistant">
            <div className="codex-msg__head">
              <div className="codex-msg__who">
                <span className="codex-msg__avatar" aria-hidden="true">
                  <Bot size={14} />
                </span>
                <span className="codex-msg__author">
                  {(run.active_model || run.model || 'Agent').split('/').pop()}
                </span>
              </div>
            </div>
            <div className="codex-msg__body prose-measure">
              <MarkdownContent
                content={
                  run.final_response ||
                  attemptList
                    .map((a) => a.answer)
                    .filter(Boolean)
                    .join('\n\n')
                }
              />
            </div>
          </article>
        ) : null}
      </div>
    );
  };

  return (
    <main className="codex-stage" aria-label="Codex agent workspace">
      {/* Compact Top Harness Header */}
      <GlassSurface tier={1} as="header" className="codex-topbar">
        <div className="codex-topbar__left">
          <button
            type="button"
            className="btn-ghost btn-icon codex-topbar__menu-btn"
            aria-label="Open threads sidebar"
            onClick={onOpenMobileNav}
          >
            <Menu size={18} aria-hidden="true" />
          </button>

          <div className="codex-topbar__title-wrap">
            <h1 className="codex-topbar__title">{activeThread.title}</h1>
          </div>
        </div>

        <div className="codex-topbar__right">
          {/* Segmented Mode Selector */}
          <div
            className="codex-mode-group"
            role="group"
            aria-label="Execution mode"
          >
            {MODE_OPTIONS.map((opt) => {
              const active = activeThread.mode === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  title={opt.hint}
                  className={`codex-mode-btn ${
                    active ? 'codex-mode-btn--active' : ''
                  }`}
                  aria-pressed={active}
                  onClick={() => setThreadMode(opt.id)}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>

          {/* Model Picker */}
          <div className="codex-model-wrap">
            <Cpu size={14} className="codex-model-icon" aria-hidden="true" />
            <label htmlFor="codex-model-select" className="sr-only">
              Active model
            </label>
            <select
              id="codex-model-select"
              className="glass-select codex-model-select"
              value={selectedModelId}
              onChange={(e) => setSelectedModelId(e.target.value)}
            >
              {chatSelectableModels.length > 0 ? (
                chatSelectableModels.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name || m.id}
                  </option>
                ))
              ) : (
                <option value={selectedModelId || 'ollama/llama3.2'}>
                  {selectedModelId || 'ollama/llama3.2'}
                </option>
              )}
            </select>
          </div>

          {/* Toggle Right Diff/Files/Trace Panel */}
          <button
            type="button"
            className={`btn-ghost btn-sm codex-topbar__inspector-btn ${
              inspectorOpen ? 'codex-topbar__inspector-btn--active' : ''
            }`}
            aria-pressed={inspectorOpen}
            onClick={() => setInspectorOpen(!inspectorOpen)}
          >
            <PanelRight size={15} aria-hidden="true" />
            <span className="codex-topbar__inspector-label">Workbench</span>
            {modifiedCount > 0 ? (
              <span className="codex-topbar__badge mono">{modifiedCount}</span>
            ) : null}
          </button>
        </div>
      </GlassSurface>

      {/* Backend Offline / Auth Banner */}
      {backendStatus === 'offline' && backendError ? (
        <div className="codex-conn-banner" role="status">
          <div className="codex-conn-banner__text">
            <AlertTriangle size={15} aria-hidden="true" />
            <span>{backendError}</span>
          </div>
          <div className="codex-conn-banner__actions">
            <button
              type="button"
              className="btn-ghost btn-sm"
              onClick={() => void refreshBackendState()}
            >
              <RefreshCw size={13} aria-hidden="true" />
              <span>Retry</span>
            </button>
            <button
              type="button"
              className="btn-primary btn-sm"
              onClick={() => setSettingsOpen(true)}
            >
              <Settings size={13} aria-hidden="true" />
              <span>Configure</span>
            </button>
          </div>
        </div>
      ) : null}

      {/* Scrollable Center Stream (flex: 1; min-height: 0 -> composer never pushed off-screen!) */}
      <div className="codex-stream" aria-label="Agent conversation stream">
        {activeThread.kind === 'durable_run' ? (
          renderDurableRunStream()
        ) : activeThread.kind === 'legacy' && activeThread.legacyHtml ? (
          <article className="codex-msg codex-msg--assistant">
            <div className="codex-msg__head">
              <div className="codex-msg__who">
                <span className="codex-msg__avatar" aria-hidden="true">
                  <Bot size={14} />
                </span>
                <span className="codex-msg__author">
                  Saved Archive (Read-only excerpt — send a reply below to continue)
                </span>
              </div>
            </div>
            <div className="codex-msg__body prose-measure">
              <MarkdownContent
                content={stripHtmlToSafeText(activeThread.legacyHtml)}
              />
            </div>
          </article>
        ) : activeThread.messages.length === 0 ? (
          <div className="codex-welcome">
            <div className="codex-welcome__hero">
              <div className="codex-welcome__orb" aria-hidden="true">
                <Sparkles size={22} />
              </div>
              <h2>What would you like the harness to build or inspect?</h2>
              <p>
                Chat directly with local Ollama or NVIDIA NIM models, attach
                repository files, review diffs live, and approve terminal or
                tool actions safely.
              </p>
            </div>

            <div className="codex-starter-grid">
              {STARTER_TASKS.map((task) => (
                <button
                  key={task.title}
                  type="button"
                  className="glass-card glass-card--interactive codex-starter-card"
                  onClick={() => {
                    setThreadMode(task.mode);
                    setPrompt(task.prompt);
                    textareaRef.current?.focus();
                  }}
                >
                  <div className="codex-starter-card__top">
                    <span className="codex-starter-card__title">
                      {task.title}
                    </span>
                    <span className="codex-mode-badge mono">
                      {task.mode.replace('durable_', '')}
                    </span>
                  </div>
                  <p className="codex-starter-card__prompt">{task.prompt}</p>
                </button>
              ))}
            </div>
          </div>
        ) : (
          activeThread.messages.map(renderMessage)
        )}
        <div ref={streamEndRef} className="codex-stream__anchor" />
      </div>

      {/* Always-Pinned Floating Bottom Composer */}
      <GlassSurface
        tier={2}
        as="footer"
        className="codex-composer"
        aria-label="Chat and task prompt composer"
      >
        <form onSubmit={handleSubmit} className="codex-composer__form">
          {/* Attached Files & Quick Harness Toggles */}
          <div className="codex-composer__bar">
            <div className="codex-composer__chips">
              <button
                type="button"
                className="codex-pill-btn"
                onClick={() => setInspectorTab('files')}
                title="Browse workspace files to attach"
              >
                <FolderOpen size={13} aria-hidden="true" />
                <span>Attach Files</span>
              </button>

              {activeThread.attachedFiles.map((file) => (
                <button
                  key={file}
                  type="button"
                  className="codex-file-chip codex-file-chip--removable mono"
                  aria-label={`Detach ${file}`}
                  onClick={() => detachWorkspaceFile(file)}
                >
                  <FileCode2 size={11} aria-hidden="true" />
                  <span>{file}</span>
                  <X size={11} aria-hidden="true" />
                </button>
              ))}
            </div>

            <div
              className="codex-composer__toggles"
              role="group"
              aria-label="Harness tool toggles"
            >
              <button
                type="button"
                className={`codex-pill-btn ${
                  capabilities.terminal ? 'codex-pill-btn--active' : ''
                }`}
                aria-pressed={capabilities.terminal}
                onClick={() =>
                  updateCapabilities({ terminal: !capabilities.terminal })
                }
              >
                <Terminal size={12} aria-hidden="true" />
                <span>Terminal</span>
              </button>

              <button
                type="button"
                className={`codex-pill-btn ${
                  capabilities.webSearch ? 'codex-pill-btn--active' : ''
                }`}
                aria-pressed={capabilities.webSearch}
                onClick={() =>
                  updateCapabilities({ webSearch: !capabilities.webSearch })
                }
              >
                <Globe size={12} aria-hidden="true" />
                <span>Web</span>
              </button>

              <button
                type="button"
                className={`codex-pill-btn ${
                  capabilities.allowWorkspaceContext
                    ? 'codex-pill-btn--active'
                    : ''
                }`}
                aria-pressed={capabilities.allowWorkspaceContext}
                onClick={() =>
                  updateCapabilities({
                    allowWorkspaceContext: !capabilities.allowWorkspaceContext,
                  })
                }
              >
                <FileCode2 size={12} aria-hidden="true" />
                <span>Workspace</span>
              </button>

              <button
                type="button"
                className={`codex-pill-btn ${
                  capabilities.autoApprove ? 'codex-pill-btn--active' : ''
                }`}
                aria-pressed={capabilities.autoApprove}
                onClick={() =>
                  updateCapabilities({ autoApprove: !capabilities.autoApprove })
                }
              >
                <Check size={12} aria-hidden="true" />
                <span>Auto-Approve</span>
              </button>
            </div>
          </div>

          {/* Prompt Input Row */}
          <div className="codex-composer__row">
            <textarea
              ref={textareaRef}
              className="codex-composer__textarea"
              rows={2}
              placeholder={
                activeThread.mode === 'durable_plan'
                  ? 'Describe the task to inspect and plan across workspace files…'
                  : activeThread.mode === 'durable_execute'
                    ? 'Describe an autonomous durable coding task…'
                    : capabilities.terminal
                      ? 'Enter a terminal command to stage for approval…'
                      : 'Ask Private Agent, run /commands, or attach files…'
              }
              aria-label="Prompt composer input"
              value={prompt}
              onChange={(e) => {
                setPrompt(e.target.value);
                e.target.style.height = 'auto';
                e.target.style.height = `${Math.min(180, e.target.scrollHeight)}px`;
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  void handleSubmit();
                }
              }}
            />

            {isStreaming ? (
              <button
                type="button"
                className="btn-danger codex-composer__send"
                onClick={stopGeneration}
                aria-label="Stop generation"
              >
                <Square size={15} aria-hidden="true" />
                <span>Stop</span>
              </button>
            ) : (
              <button
                type="submit"
                className="btn-primary codex-composer__send"
                disabled={!prompt.trim()}
                aria-label="Send message"
              >
                <Send size={15} aria-hidden="true" />
                <span>
                  {activeThread.mode === 'durable_plan'
                    ? 'Plan'
                    : activeThread.mode === 'durable_execute'
                      ? 'Run'
                      : 'Send'}
                </span>
              </button>
            )}
          </div>
        </form>
      </GlassSurface>
    </main>
  );
}
