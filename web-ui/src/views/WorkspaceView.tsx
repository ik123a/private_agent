import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  Bot,
  Check,
  ChevronDown,
  ChevronRight,
  Database,
  FolderLock,
  Globe,
  Layers,
  MessageSquarePlus,
  Paperclip,
  Pin,
  Plus,
  RotateCcw,
  Search,
  Send,
  ShieldAlert,
  Square,
  Terminal,
  User,
  X,
} from 'lucide-react';
import { EmptyState } from '../components/EmptyState';
import { GlassSurface } from '../components/GlassSurface';
import { StatusPill } from '../components/StatusPill';
import { buildRedactedTraceObject } from '../data/seed';
import { useStudioStore } from '../state/useStudioStore';
import type { Message, RunRecord } from '../types/workspace';

/* -------------------------------------------------------------------------- */
/* Safe Token-Parsed Markdown Renderer (Zero dangerouslySetInnerHTML)         */
/* -------------------------------------------------------------------------- */

function renderInlineTokens(text: string, keyPrefix: string): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  const tokenRegex =
    /(`[^`]+`|\*\*[^*]+\*\*|(?<![\p{L}\p{N}_])_(?!\s)[^_]+?(?<!\s)_(?![\p{L}\p{N}_])|\*(?!\s)[^*]+?(?<!\s)\*)/gu;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let idx = 0;

  while ((match = tokenRegex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith('`') && token.endsWith('`') && token.length >= 2) {
      nodes.push(
        <code key={`${keyPrefix}-c-${idx}`}>{token.slice(1, -1)}</code>,
      );
    } else if (
      token.startsWith('**') &&
      token.endsWith('**') &&
      token.length >= 4
    ) {
      nodes.push(
        <strong key={`${keyPrefix}-b-${idx}`}>{token.slice(2, -2)}</strong>,
      );
    } else if (
      (token.startsWith('_') && token.endsWith('_')) ||
      (token.startsWith('*') && token.endsWith('*'))
    ) {
      nodes.push(
        <em key={`${keyPrefix}-i-${idx}`}>{token.slice(1, -1)}</em>,
      );
    } else {
      nodes.push(token);
    }
    lastIndex = match.index + token.length;
    idx += 1;
  }

  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex));
  }

  return nodes;
}

export function MarkdownContent({
  content,
  className = '',
}: {
  content: string;
  className?: string;
}) {
  const blocks = useMemo(() => {
    const lines = content.replace(/\r\n/g, '\n').split('\n');
    const result: React.ReactNode[] = [];
    let i = 0;
    let blockKey = 0;

    while (i < lines.length) {
      const line = lines[i];

      if (!line.trim()) {
        i += 1;
        continue;
      }

      // Fenced code block
      if (line.trim().startsWith('```')) {
        const lang = line.trim().slice(3).trim();
        const codeLines: string[] = [];
        i += 1;
        while (i < lines.length && !lines[i].trim().startsWith('```')) {
          codeLines.push(lines[i]);
          i += 1;
        }
        if (i < lines.length && lines[i].trim().startsWith('```')) {
          i += 1;
        }
        result.push(
          <div className="md-code-block" key={`blk-${blockKey++}`}>
            {lang ? <span className="md-code-lang mono">{lang}</span> : null}
            <pre>
              <code>{codeLines.join('\n')}</code>
            </pre>
          </div>,
        );
        continue;
      }

      // Headings (# -> h2, ## -> h3, ###/#### -> h4 to preserve single h1 per view)
      const headingMatch = /^(#{1,4})\s+(.+)$/.exec(line.trim());
      if (headingMatch) {
        const level = headingMatch[1].length;
        const headingText = headingMatch[2];
        const key = `blk-${blockKey++}`;
        const children = renderInlineTokens(headingText, key);
        if (level === 1) {
          result.push(
            <h2 className="md-h2" key={key}>
              {children}
            </h2>,
          );
        } else if (level === 2) {
          result.push(
            <h3 className="md-h3" key={key}>
              {children}
            </h3>,
          );
        } else {
          result.push(
            <h4 className="md-h4" key={key}>
              {children}
            </h4>,
          );
        }
        i += 1;
        continue;
      }

      // Unordered list
      if (/^\s*[-*]\s+/.test(line)) {
        const items: string[] = [];
        while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
          items.push(lines[i].replace(/^\s*[-*]\s+/, ''));
          i += 1;
        }
        const listKey = `blk-${blockKey++}`;
        result.push(
          <ul className="md-list" key={listKey}>
            {items.map((item, idx) => (
              <li key={`${listKey}-li-${idx}`}>
                {renderInlineTokens(item, `${listKey}-li-${idx}`)}
              </li>
            ))}
          </ul>,
        );
        continue;
      }

      // Ordered list
      if (/^\s*\d+\.\s+/.test(line)) {
        const items: string[] = [];
        while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
          items.push(lines[i].replace(/^\s*\d+\.\s+/, ''));
          i += 1;
        }
        const listKey = `blk-${blockKey++}`;
        result.push(
          <ol className="md-list md-list--ordered" key={listKey}>
            {items.map((item, idx) => (
              <li key={`${listKey}-ol-${idx}`}>
                {renderInlineTokens(item, `${listKey}-ol-${idx}`)}
              </li>
            ))}
          </ol>,
        );
        continue;
      }

      // Paragraph
      const paraLines: string[] = [];
      while (
        i < lines.length &&
        lines[i].trim() !== '' &&
        !lines[i].trim().startsWith('```') &&
        !/^(#{1,4})\s+/.test(lines[i].trim()) &&
        !/^\s*[-*]\s+/.test(lines[i]) &&
        !/^\s*\d+\.\s+/.test(lines[i])
      ) {
        paraLines.push(lines[i].trim());
        i += 1;
      }
      const paraKey = `blk-${blockKey++}`;
      result.push(
        <p className="md-p" key={paraKey}>
          {renderInlineTokens(paraLines.join(' '), paraKey)}
        </p>,
      );
    }

    return result;
  }, [content]);

  return <div className={`md-prose ${className}`.trim()}>{blocks}</div>;
}

/* -------------------------------------------------------------------------- */
/* Helpers & Sub-components                                                   */
/* -------------------------------------------------------------------------- */

function formatShortTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

interface TraceCardProps {
  run: RunRecord;
  piiRedaction: boolean;
  onApproveStep: (runId: string, stepId: string) => void;
  onDenyStep: (runId: string, stepId: string) => void;
  onInspectRun: (runId: string) => void;
}

function ToolCallTraceCard({
  run,
  piiRedaction,
  onApproveStep,
  onDenyStep,
  onInspectRun,
}: TraceCardProps) {
  const displayRun = useMemo(
    () => buildRedactedTraceObject(run, piiRedaction),
    [run, piiRedaction],
  );
  const hasPendingApproval = displayRun.steps.some(
    (s) => s.status === 'awaiting_approval',
  );
  const [expanded, setExpanded] = useState<boolean>(hasPendingApproval);
  const bodyId = `trace-body-${displayRun.id}`;

  return (
    <GlassSurface tier={2} className="trace-card">
      <div className="trace-card__header">
        <button
          type="button"
          className="trace-card__toggle"
          title={displayRun.title}
          aria-expanded={expanded}
          aria-controls={bodyId}
          onClick={() => setExpanded((prev) => !prev)}
        >
          {expanded ? (
            <ChevronDown size={16} aria-hidden="true" />
          ) : (
            <ChevronRight size={16} aria-hidden="true" />
          )}
          <Terminal size={15} className="trace-card__icon" aria-hidden="true" />
          <span className="trace-card__run-id mono">{displayRun.id}</span>
          <span className="trace-card__step-count">
            {displayRun.steps.length}{' '}
            {displayRun.steps.length === 1 ? 'step' : 'steps'}
          </span>
        </button>

        <div className="trace-card__header-meta">
          <StatusPill status={displayRun.status} />
          <button
            type="button"
            className="btn-ghost btn-sm"
            onClick={() => onInspectRun(displayRun.id)}
          >
            Inspect
          </button>
        </div>
      </div>

      {expanded ? (
        <div id={bodyId} className="trace-card__body">
          {displayRun.errorMessage ? (
            <div className="trace-card__error" role="alert">
              <AlertTriangle size={14} aria-hidden="true" />
              <span>{displayRun.errorMessage}</span>
            </div>
          ) : null}

          {displayRun.steps.map((step) => (
            <div key={step.id} className="trace-step">
              <div className="trace-step__top">
                <div className="trace-step__title-wrap">
                  <span className="trace-step__name mono">{step.name}</span>
                  <span className="trace-step__duration mono">
                    {step.durationMs} ms
                  </span>
                </div>
                <StatusPill status={step.status} />
              </div>

              <p className="trace-step__summary">{step.summary}</p>

              {step.inputPreview ? (
                <div className="trace-step__io">
                  <span className="trace-step__io-label">Input</span>
                  <code className="trace-step__io-code">
                    {step.inputPreview}
                  </code>
                </div>
              ) : null}

              {step.outputPreview ? (
                <div className="trace-step__io">
                  <span className="trace-step__io-label">Output</span>
                  <code className="trace-step__io-code">
                    {step.outputPreview}
                  </code>
                </div>
              ) : null}

              {step.status === 'awaiting_approval' ? (
                <div className="trace-step__gate" role="group" aria-label={`Approval gate for ${step.name}`}>
                  <span className="trace-step__gate-note">
                    <ShieldAlert size={14} aria-hidden="true" />
                    Human approval required before execution
                  </span>
                  <div className="trace-step__gate-actions">
                    <button
                      type="button"
                      className="btn-primary btn-sm"
                      onClick={() => onApproveStep(displayRun.id, step.id)}
                    >
                      <Check size={14} aria-hidden="true" />
                      Approve
                    </button>
                    <button
                      type="button"
                      className="btn-danger btn-sm"
                      onClick={() => onDenyStep(displayRun.id, step.id)}
                    >
                      <X size={14} aria-hidden="true" />
                      Deny
                    </button>
                  </div>
                </div>
              ) : null}
            </div>
          ))}
        </div>
      ) : null}
    </GlassSurface>
  );
}

const PRESET_ATTACHMENTS = [
  'staging-egress.log',
  'sandbox-policy.md',
  'vram-profile.json',
];

/* -------------------------------------------------------------------------- */
/* WorkspaceView                                                              */
/* -------------------------------------------------------------------------- */

export function WorkspaceView() {
  const {
    state,
    activeSession,
    loadedModels,
    activeModel,
    isStreaming,
    streamingSessionId,
    selectSession,
    createSession,
    setSessionModel,
    sendPrompt,
    stopStreaming,
    retryMessageError,
    approveToolStep,
    denyToolStep,
    openRunInspector,
    navigate,
  } = useStudioStore();

  const [sessionSearch, setSessionSearch] = useState('');
  const [mobileSessionsOpen, setMobileSessionsOpen] = useState(false);

  // Composer state
  const [promptText, setPromptText] = useState('');
  const [validationError, setValidationError] = useState<string | null>(null);
  const [localMemory, setLocalMemory] = useState(true);
  const [fileSandbox, setFileSandbox] = useState(true);
  const [webGrounding, setWebGrounding] = useState(false);
  const [attachments, setAttachments] = useState<string[]>([]);
  const [customAttachment, setCustomAttachment] = useState('');
  const [simulateStall, setSimulateStall] = useState(false);

  const mobileSessionBtnRef = useRef<HTMLButtonElement | null>(null);
  const mobileDrawerCloseRef = useRef<HTMLButtonElement | null>(null);
  const wasMobileSessionsOpenRef = useRef(false);
  const streamBottomRef = useRef<HTMLDivElement | null>(null);
  const prevSessionIdRef = useRef<string>(activeSession?.id ?? '');
  const prevMessageCountRef = useRef<number>(
    activeSession?.messages.length ?? 0,
  );

  // Automatically gate Web Grounding when Air-Gapped Mode is enabled
  useEffect(() => {
    if (state.privacy.airGappedMode && webGrounding) {
      setWebGrounding(false);
    }
  }, [state.privacy.airGappedMode, webGrounding]);

  // Mobile session drawer Escape + focus management
  useEffect(() => {
    if (mobileSessionsOpen) {
      wasMobileSessionsOpenRef.current = true;
      const timer = window.setTimeout(() => {
        mobileDrawerCloseRef.current?.focus();
      }, 15);
      const handleEsc = (event: KeyboardEvent) => {
        if (event.key === 'Escape') {
          setMobileSessionsOpen(false);
        }
      };
      window.addEventListener('keydown', handleEsc);
      return () => {
        window.clearTimeout(timer);
        window.removeEventListener('keydown', handleEsc);
      };
    }

    if (wasMobileSessionsOpenRef.current) {
      wasMobileSessionsOpenRef.current = false;
      mobileSessionBtnRef.current?.focus();
    }
    return undefined;
  }, [mobileSessionsOpen]);

  // Scroll smoothly only when a new message is appended to the same active session
  useEffect(() => {
    if (!activeSession) return;
    const sameSession = prevSessionIdRef.current === activeSession.id;
    const messageAppended =
      activeSession.messages.length > prevMessageCountRef.current;

    if (sameSession && messageAppended) {
      streamBottomRef.current?.scrollIntoView({
        behavior: 'smooth',
        block: 'end',
      });
    }

    prevSessionIdRef.current = activeSession.id;
    prevMessageCountRef.current = activeSession.messages.length;
  }, [activeSession?.id, activeSession?.messages.length]);

  const filteredSessions = useMemo(() => {
    const q = sessionSearch.trim().toLowerCase();
    const list = q
      ? state.sessions.filter(
          (s) =>
            s.title.toLowerCase().includes(q) ||
            s.messages.some((m) => m.content.toLowerCase().includes(q)),
        )
      : state.sessions;

    return [...list].sort((a, b) => {
      if (Boolean(a.pinned) !== Boolean(b.pinned)) {
        return a.pinned ? -1 : 1;
      }
      return b.updatedAt.localeCompare(a.updatedAt);
    });
  }, [sessionSearch, state.sessions]);

  const runsById = useMemo(() => {
    const map = new Map<string, RunRecord>();
    for (const run of state.runs) {
      map.set(run.id, run);
    }
    return map;
  }, [state.runs]);

  const handleCreateSession = () => {
    createSession();
    setValidationError(null);
    setMobileSessionsOpen(false);
  };

  const handleSelectSession = (sessionId: string) => {
    selectSession(sessionId);
    setValidationError(null);
    setMobileSessionsOpen(false);
  };

  const toggleAttachment = (name: string) => {
    setAttachments((prev) =>
      prev.includes(name) ? prev.filter((item) => item !== name) : [...prev, name],
    );
  };

  const handleAddCustomAttachment = () => {
    const trimmed = customAttachment.trim();
    if (!trimmed) return;
    if (!attachments.includes(trimmed)) {
      setAttachments((prev) => [...prev, trimmed]);
    }
    setCustomAttachment('');
  };

  const handleSubmitPrompt = (event?: React.FormEvent) => {
    if (event) event.preventDefault();
    if (isStreaming) {
      stopStreaming();
      return;
    }

    const trimmed = promptText.trim();
    if (!trimmed) {
      setValidationError('Enter a prompt or instruction before sending.');
      return;
    }

    if (loadedModels.length === 0) {
      setValidationError(
        'No local model is currently loaded. Open Models & Privacy to load one.',
      );
      return;
    }

    const sent = sendPrompt(activeSession.id, trimmed, {
      modelId: activeModel?.id,
      capabilities: {
        localMemory,
        fileSandbox,
        webGrounding: state.privacy.airGappedMode ? false : webGrounding,
      },
      attachments: attachments.length > 0 ? attachments : undefined,
      simulateTransientFailure: simulateStall,
    });

    if (sent) {
      setPromptText('');
      setValidationError(null);
    }
  };

  const renderSessionSidebarContent = (isDrawer: boolean) => (
    <div className="ws-sessions__inner">
      <div className="ws-sessions__header">
        <h2 className="ws-sessions__heading">Sessions</h2>
        <div className="ws-sessions__header-actions">
          <button
            type="button"
            className="btn-primary btn-sm"
            onClick={handleCreateSession}
          >
            <MessageSquarePlus size={14} aria-hidden="true" />
            <span>New Session</span>
          </button>
          {isDrawer ? (
            <button
              ref={mobileDrawerCloseRef}
              type="button"
              className="btn-ghost btn-icon"
              aria-label="Close session drawer"
              onClick={() => setMobileSessionsOpen(false)}
            >
              <X size={16} aria-hidden="true" />
            </button>
          ) : null}
        </div>
      </div>

      <div className="ws-sessions__search">
        <Search size={14} className="ws-sessions__search-icon" aria-hidden="true" />
        <input
          type="search"
          className="glass-input ws-sessions__search-input"
          placeholder="Filter sessions…"
          aria-label="Search sessions"
          value={sessionSearch}
          onChange={(e) => setSessionSearch(e.target.value)}
        />
      </div>

      <div className="ws-sessions__list" role="list">
        {filteredSessions.length === 0 ? (
          <div className="ws-sessions__empty">
            No sessions match &ldquo;{sessionSearch}&rdquo;.
          </div>
        ) : (
          filteredSessions.map((session) => {
            const isSelected = session.id === activeSession.id;
            const isSessionStreaming = streamingSessionId === session.id;
            return (
              <button
                key={session.id}
                type="button"
                role="listitem"
                className={`glass-card glass-card--interactive ws-session-item ${
                  isSelected ? 'glass-card--selected' : ''
                }`}
                aria-current={isSelected ? 'true' : undefined}
                onClick={() => handleSelectSession(session.id)}
              >
                <div className="ws-session-item__top">
                  <span className="ws-session-item__title">{session.title}</span>
                  {session.pinned ? (
                    <Pin size={13} className="ws-session-item__pin" aria-label="Pinned session" />
                  ) : null}
                </div>
                <div className="ws-session-item__meta">
                  <span className="mono">{session.messages.length} msgs</span>
                  <span>
                    {isSessionStreaming
                      ? 'Streaming…'
                      : formatShortTime(session.updatedAt)}
                  </span>
                </div>
              </button>
            );
          })
        )}
      </div>
    </div>
  );

  const renderMessage = (msg: Message) => {
    const isUser = msg.role === 'user';
    const linkedRun = msg.runId ? runsById.get(msg.runId) : undefined;

    return (
      <article
        key={msg.id}
        className={`glass-card ws-message ${
          isUser ? 'ws-message--user' : 'ws-message--assistant'
        }`}
      >
        <div className="ws-message__header">
          <div className="ws-message__author">
            <span className="ws-message__avatar" aria-hidden="true">
              {isUser ? <User size={14} /> : <Bot size={14} />}
            </span>
            <span className="ws-message__role">
              {isUser ? 'Operator' : msg.modelName ?? 'Local Agent'}
            </span>
            {msg.isStreaming ? (
              <StatusPill status="running" labelOverride="Streaming" />
            ) : null}
          </div>
          <span className="ws-message__time mono">
            {formatShortTime(msg.timestamp)}
          </span>
        </div>

        {isUser && (msg.capabilities || (msg.attachments && msg.attachments.length > 0)) ? (
          <div className="ws-message__tags">
            {msg.capabilities?.localMemory ? (
              <span className="ws-tag-chip">Local Memory</span>
            ) : null}
            {msg.capabilities?.fileSandbox ? (
              <span className="ws-tag-chip">File Sandbox</span>
            ) : null}
            {msg.capabilities?.webGrounding ? (
              <span className="ws-tag-chip">Web Grounding</span>
            ) : null}
            {msg.attachments?.map((att) => (
              <span key={att} className="ws-tag-chip mono">
                <Paperclip size={11} aria-hidden="true" />
                {att}
              </span>
            ))}
          </div>
        ) : null}

        <div className="ws-message__body prose-measure">
          {msg.content ? (
            <MarkdownContent content={msg.content} />
          ) : msg.isStreaming ? (
            <p className="ws-message__streaming-placeholder">
              Generating local token stream…
            </p>
          ) : null}
        </div>

        {msg.errorRecovery ? (
          <div className="ws-error-banner" role="alert">
            <div className="ws-error-banner__text">
              <AlertTriangle size={16} aria-hidden="true" />
              <span>{msg.errorRecovery.message}</span>
            </div>
            <button
              type="button"
              className="btn-primary btn-sm"
              onClick={() => retryMessageError(activeSession.id, msg.id)}
            >
              <RotateCcw size={14} aria-hidden="true" />
              Retry
            </button>
          </div>
        ) : null}

        {linkedRun ? (
          <ToolCallTraceCard
            run={linkedRun}
            piiRedaction={state.privacy.piiRedaction}
            onApproveStep={approveToolStep}
            onDenyStep={denyToolStep}
            onInspectRun={(runId) => openRunInspector(runId)}
          />
        ) : null}
      </article>
    );
  };

  return (
    <section className="view-layout ws-view" aria-label="Workspace">
      {/* View Header */}
      <header className="view-header">
        <div className="view-header__title-group">
          <h1>Workspace</h1>
          <p className="view-header__subtitle">
            {activeSession.title} ·{' '}
            {activeModel ? activeModel.name : 'No model loaded'}
          </p>
        </div>
        <div className="view-header__actions">
          <StatusPill
            status={state.privacy.airGappedMode ? 'air_gapped' : 'hybrid'}
          />
          {state.privacy.piiRedaction ? (
            <span className="status-pill status-pill--info">PII Redaction On</span>
          ) : null}
        </div>
      </header>

      {/* Mobile Compact Session Bar (< 1024px) */}
      <GlassSurface tier={1} className="ws-mobile-bar">
        <button
          ref={mobileSessionBtnRef}
          type="button"
          className="btn-ghost ws-mobile-bar__picker"
          aria-expanded={mobileSessionsOpen}
          aria-controls="ws-mobile-sessions-drawer"
          onClick={() => setMobileSessionsOpen(true)}
        >
          <Layers size={16} aria-hidden="true" />
          <span className="ws-mobile-bar__title">{activeSession.title}</span>
          <span className="ws-mobile-bar__count mono">
            {activeSession.messages.length}
          </span>
        </button>

        <button
          type="button"
          className="btn-primary ws-mobile-bar__new"
          aria-label="New Session"
          onClick={handleCreateSession}
        >
          <MessageSquarePlus size={16} aria-hidden="true" />
          <span>New</span>
        </button>
      </GlassSurface>

      {/* Mobile Session Drawer */}
      {mobileSessionsOpen ? (
        <div
          className="ws-drawer-backdrop"
          role="presentation"
          onClick={(e) => {
            if (e.target === e.currentTarget) {
              setMobileSessionsOpen(false);
            }
          }}
        >
          <GlassSurface
            id="ws-mobile-sessions-drawer"
            tier={3}
            as="aside"
            role="dialog"
            aria-modal="true"
            aria-label="Sessions drawer"
            className="ws-mobile-drawer"
          >
            {renderSessionSidebarContent(true)}
          </GlassSurface>
        </div>
      ) : null}

      {/* Two-Column Desktop Interior */}
      <div className="ws-grid">
        {/* Desktop Session Sidebar */}
        <GlassSurface
          tier={1}
          as="aside"
          className="ws-sidebar"
          aria-label="Conversation sessions"
        >
          {renderSessionSidebarContent(false)}
        </GlassSurface>

        {/* Conversation Stage + Floating Composer */}
        <div className="ws-stage">
          <div className="ws-stream" aria-label="Conversation stream">
            {activeSession.messages.length === 0 ? (
              <EmptyState
                icon={<Terminal size={22} />}
                title="Start a private local session"
                description="Send an instruction below to run local inference with optional Vault memory retrieval and sandboxed tool inspection."
              />
            ) : (
              activeSession.messages.map(renderMessage)
            )}
            <div
              ref={streamBottomRef}
              className="ws-stream__bottom"
              aria-hidden="true"
            />
          </div>

          {/* Floating Tier-2 Glass Prompt Composer */}
          <GlassSurface
            tier={2}
            as="footer"
            className="ws-composer"
            aria-label="Prompt composer"
          >
            <form onSubmit={handleSubmitPrompt} className="ws-composer__form">
              {/* Top Controls Row: Model Select + Capability Toggles */}
              <div className="ws-composer__controls">
                <div className="ws-composer__model-wrap">
                  <label htmlFor="ws-model-select" className="sr-only">
                    Active local model
                  </label>
                  {loadedModels.length > 0 ? (
                    <select
                      id="ws-model-select"
                      className="glass-select ws-composer__model-select"
                      value={activeModel?.id ?? ''}
                      onChange={(e) =>
                        setSessionModel(activeSession.id, e.target.value)
                      }
                    >
                      {loadedModels.map((model) => (
                        <option key={model.id} value={model.id}>
                          {model.name} ({model.quantization})
                        </option>
                      ))}
                    </select>
                  ) : (
                    <div className="ws-composer__no-model">
                      <span>No local models loaded.</span>
                      <button
                        type="button"
                        className="btn-ghost btn-sm"
                        onClick={() => navigate('models')}
                      >
                        Load Model
                      </button>
                    </div>
                  )}
                </div>

                <div
                  className="ws-composer__toggles"
                  role="group"
                  aria-label="Agent capabilities"
                >
                  <button
                    type="button"
                    className={`cap-toggle ${localMemory ? 'cap-toggle--active' : ''}`}
                    aria-pressed={localMemory}
                    onClick={() => setLocalMemory((prev) => !prev)}
                  >
                    <Database size={14} aria-hidden="true" />
                    <span>Local Memory</span>
                  </button>

                  <button
                    type="button"
                    className={`cap-toggle ${fileSandbox ? 'cap-toggle--active' : ''}`}
                    aria-pressed={fileSandbox}
                    onClick={() => setFileSandbox((prev) => !prev)}
                  >
                    <FolderLock size={14} aria-hidden="true" />
                    <span>File Sandbox</span>
                  </button>

                  <button
                    type="button"
                    className={`cap-toggle ${
                      !state.privacy.airGappedMode && webGrounding
                        ? 'cap-toggle--active'
                        : ''
                    }`}
                    aria-pressed={!state.privacy.airGappedMode && webGrounding}
                    disabled={state.privacy.airGappedMode}
                    title={
                      state.privacy.airGappedMode
                        ? 'Locked off while Air-Gapped Mode is enabled'
                        : 'Toggle external web grounding'
                    }
                    onClick={() => setWebGrounding((prev) => !prev)}
                  >
                    <Globe size={14} aria-hidden="true" />
                    <span>Web Grounding</span>
                  </button>
                </div>
              </div>

              {state.privacy.airGappedMode ? (
                <p className="ws-composer__airgap-notice">
                  Air-Gapped Mode is active — Web Grounding is locked off to prevent
                  outbound network requests.
                </p>
              ) : null}

              {/* Attachment Chips & Simulation Option */}
              <div className="ws-composer__attachments">
                <div className="ws-composer__chips">
                  {PRESET_ATTACHMENTS.map((file) => {
                    const attached = attachments.includes(file);
                    return (
                      <button
                        key={file}
                        type="button"
                        className={`att-chip ${attached ? 'att-chip--active' : ''}`}
                        aria-pressed={attached}
                        onClick={() => toggleAttachment(file)}
                      >
                        <Paperclip size={12} aria-hidden="true" />
                        <span className="mono">{file}</span>
                      </button>
                    );
                  })}
                  {attachments
                    .filter((a) => !PRESET_ATTACHMENTS.includes(a))
                    .map((custom) => (
                      <button
                        key={custom}
                        type="button"
                        className="att-chip att-chip--active"
                        aria-label={`Remove attachment ${custom}`}
                        onClick={() => toggleAttachment(custom)}
                      >
                        <Paperclip size={12} aria-hidden="true" />
                        <span className="mono">{custom}</span>
                        <X size={12} aria-hidden="true" />
                      </button>
                    ))}
                </div>

                <div className="ws-composer__attach-add">
                  <input
                    type="text"
                    className="glass-input ws-composer__attach-input"
                    placeholder="Add file chip…"
                    aria-label="Custom attachment filename"
                    value={customAttachment}
                    onChange={(e) => setCustomAttachment(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault();
                        handleAddCustomAttachment();
                      }
                    }}
                  />
                  <button
                    type="button"
                    className="btn-ghost btn-sm btn-icon"
                    aria-label="Add attachment chip"
                    onClick={handleAddCustomAttachment}
                  >
                    <Plus size={14} aria-hidden="true" />
                  </button>
                </div>
              </div>

              {/* Prompt Input + Submit/Stop */}
              <div className="ws-composer__input-row">
                <textarea
                  className="glass-textarea ws-composer__textarea"
                  rows={2}
                  placeholder="Ask your local agent to audit logs, query Vault notes, or inspect code…"
                  aria-label="Prompt input"
                  value={promptText}
                  onChange={(e) => {
                    setPromptText(e.target.value);
                    if (validationError) setValidationError(null);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      handleSubmitPrompt();
                    }
                  }}
                />

                <div className="ws-composer__submit-col">
                  {isStreaming ? (
                    <button
                      type="button"
                      className="btn-danger ws-composer__send-btn"
                      onClick={stopStreaming}
                    >
                      <Square size={15} aria-hidden="true" />
                      <span>Stop</span>
                    </button>
                  ) : (
                    <button
                      type="submit"
                      className="btn-primary ws-composer__send-btn"
                      disabled={loadedModels.length === 0}
                    >
                      <Send size={15} aria-hidden="true" />
                      <span>Send</span>
                    </button>
                  )}

                  <label className="ws-composer__stall-toggle">
                    <input
                      type="checkbox"
                      checked={simulateStall}
                      onChange={(e) => setSimulateStall(e.target.checked)}
                    />
                    <span>Simulate stall</span>
                  </label>
                </div>
              </div>

              {validationError ? (
                <p className="ws-composer__validation" role="alert">
                  <AlertTriangle size={14} aria-hidden="true" />
                  <span>{validationError}</span>
                </p>
              ) : null}
            </form>
          </GlassSurface>
        </div>
      </div>
    </section>
  );
}
