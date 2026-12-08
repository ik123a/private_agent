import { useMemo, useState } from 'react';
import {
  ChevronDown,
  ChevronRight,
  Command,
  GitBranch,
  History,
  MessageSquare,
  MessageSquarePlus,
  Moon,
  PlayCircle,
  Search,
  Settings,
  Shield,
  Sun,
  Trash2,
  X,
} from 'lucide-react';
import { useHarnessStore } from '../state/useHarnessStore';
import { GlassSurface } from './GlassSurface';
import { StatusPill } from './StatusPill';

function formatRelativeTime(isoOrEpoch: string | number | undefined): string {
  if (!isoOrEpoch) return '';
  const date =
    typeof isoOrEpoch === 'number'
      ? new Date(isoOrEpoch > 1e12 ? isoOrEpoch : isoOrEpoch * 1000)
      : new Date(isoOrEpoch);
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

export function ThreadSidebar({
  mobileOpen,
  onCloseMobile,
}: {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}) {
  const {
    backendStatus,
    workspaceRootPath,
    gitStatus,
    runs,
    legacyConversations,
    threads,
    activeThread,
    theme,
    createNewThread,
    selectThread,
    selectRun,
    selectLegacyConversation,
    deleteThread,
    toggleTheme,
    setSettingsOpen,
    setCommandPaletteOpen,
  } = useHarnessStore();

  const [query, setQuery] = useState('');
  const [legacyExpanded, setLegacyExpanded] = useState(false);

  const q = query.trim().toLowerCase();

  const filteredThreads = useMemo(() => {
    const list = q
      ? threads.filter(
          (t) =>
            t.title.toLowerCase().includes(q) ||
            t.messages.some((m) => m.content.toLowerCase().includes(q)),
        )
      : threads;
    return list;
  }, [q, threads]);

  const filteredRuns = useMemo(() => {
    const list = q
      ? runs.filter(
          (r) =>
            (r.goal || '').toLowerCase().includes(q) ||
            (r.model || '').toLowerCase().includes(q) ||
            (r.state || '').toLowerCase().includes(q),
        )
      : runs;
    return list.slice(0, 12);
  }, [q, runs]);

  const filteredLegacy = useMemo(() => {
    if (!q) return legacyConversations.slice(0, 10);
    return legacyConversations.filter((c) =>
      (c.title || '').toLowerCase().includes(q),
    );
  }, [legacyConversations, q]);

  const workspaceName = useMemo(() => {
    const clean = workspaceRootPath.replace(/\\/g, '/');
    return clean.split('/').filter(Boolean).pop() || 'private_agent';
  }, [workspaceRootPath]);

  const renderContent = (isDrawer: boolean) => (
    <div className="codex-rail__inner">
      <div className="codex-rail__top">
        <div className="codex-rail__brand">
          <div className="codex-rail__brand-mark" aria-hidden="true">
            <Shield size={16} />
          </div>
          <div className="codex-rail__brand-copy">
            <span className="codex-rail__brand-name">Private Agent</span>
            <span className="codex-rail__brand-sub mono">{workspaceName}</span>
          </div>
          {isDrawer ? (
            <button
              type="button"
              className="btn-ghost btn-icon"
              aria-label="Close thread sidebar"
              onClick={onCloseMobile}
            >
              <X size={18} aria-hidden="true" />
            </button>
          ) : null}
        </div>

        <div className="codex-rail__actions">
          <button
            type="button"
            className="btn-primary codex-rail__new-btn"
            onClick={() => {
              createNewThread('agent');
              onCloseMobile();
            }}
          >
            <MessageSquarePlus size={15} aria-hidden="true" />
            <span>New Thread</span>
          </button>

          <button
            type="button"
            className="btn-ghost btn-icon"
            title="Command Palette (Ctrl+K)"
            aria-label="Open Command Palette"
            onClick={() => {
              onCloseMobile();
              setCommandPaletteOpen(true);
            }}
          >
            <Command size={15} aria-hidden="true" />
          </button>
        </div>

        <div className="codex-rail__search">
          <Search
            size={14}
            className="codex-rail__search-icon"
            aria-hidden="true"
          />
          <input
            type="search"
            className="glass-input codex-rail__search-input"
            placeholder="Filter threads & tasks…"
            aria-label="Filter threads and tasks"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
      </div>

      <div className="codex-rail__scroll">
        {/* Interactive Threads */}
        <section className="codex-rail__group" aria-label="Agent Threads">
          <div className="codex-rail__group-head">
            <span>Threads</span>
            <span className="mono">{filteredThreads.length}</span>
          </div>
          <div className="codex-rail__list" role="list">
            {filteredThreads.map((thread) => {
              const selected = thread.id === activeThread.id;
              return (
                <div
                  key={thread.id}
                  role="listitem"
                  className={`codex-thread-item ${
                    selected ? 'codex-thread-item--active' : ''
                  }`}
                >
                  <button
                    type="button"
                    className="codex-thread-item__btn"
                    aria-current={selected ? 'true' : undefined}
                    onClick={() => {
                      selectThread(thread.id);
                      onCloseMobile();
                    }}
                  >
                    {thread.kind === 'durable_run' ? (
                      <PlayCircle
                        size={14}
                        className="codex-thread-item__icon"
                        aria-hidden="true"
                      />
                    ) : (
                      <MessageSquare
                        size={14}
                        className="codex-thread-item__icon"
                        aria-hidden="true"
                      />
                    )}
                    <span className="codex-thread-item__body">
                      <span className="codex-thread-item__title">
                        {thread.title}
                      </span>
                      <span className="codex-thread-item__meta mono">
                        {thread.mode.replace('durable_', '')} ·{' '}
                        {formatRelativeTime(thread.updatedAt)}
                      </span>
                    </span>
                  </button>
                  {threads.length > 1 ? (
                    <button
                      type="button"
                      className="codex-thread-item__del"
                      aria-label={`Remove ${thread.title}`}
                      onClick={(e) => {
                        e.stopPropagation();
                        deleteThread(thread.id);
                      }}
                    >
                      <Trash2 size={13} aria-hidden="true" />
                    </button>
                  ) : null}
                </div>
              );
            })}
          </div>
        </section>

        {/* Durable Backend Runs */}
        {filteredRuns.length > 0 ? (
          <section className="codex-rail__group" aria-label="Durable Runs">
            <div className="codex-rail__group-head">
              <span>Durable Runs</span>
              <span className="mono">{filteredRuns.length}</span>
            </div>
            <div className="codex-rail__list" role="list">
              {filteredRuns.map((run) => {
                const isSelected =
                  activeThread.kind === 'durable_run' &&
                  activeThread.runId === run.id;
                return (
                  <button
                    key={run.id}
                    type="button"
                    role="listitem"
                    className={`codex-run-item ${
                      isSelected ? 'codex-run-item--active' : ''
                    }`}
                    onClick={() => {
                      selectRun(run.id);
                      onCloseMobile();
                    }}
                  >
                    <span
                      className={`codex-run-dot codex-run-dot--${run.state.toLowerCase()}`}
                      aria-hidden="true"
                    />
                    <span className="codex-thread-item__body">
                      <span className="codex-thread-item__title">
                        {run.goal}
                      </span>
                      <span className="codex-thread-item__meta mono">
                        {(run.state || 'queued').toLowerCase().replace(/_/g, ' ')}
                        {run.model
                          ? ` · ${run.model.split('/').pop()}`
                          : run.mode
                            ? ` · ${run.mode}`
                            : ''}
                      </span>
                    </span>
                  </button>
                );
              })}
            </div>
          </section>
        ) : null}

        {/* Read-only Legacy Conversations from data/conversations.json */}
        {filteredLegacy.length > 0 ? (
          <section
            className="codex-rail__group"
            aria-label="Saved Conversations"
          >
            <button
              type="button"
              className="codex-rail__collapse-btn"
              aria-expanded={legacyExpanded}
              onClick={() => setLegacyExpanded((p) => !p)}
            >
              {legacyExpanded ? (
                <ChevronDown size={13} aria-hidden="true" />
              ) : (
                <ChevronRight size={13} aria-hidden="true" />
              )}
              <History size={13} aria-hidden="true" />
              <span>Saved Archive</span>
              <span className="mono codex-rail__count">
                {filteredLegacy.length}
              </span>
            </button>
            {legacyExpanded ? (
              <div className="codex-rail__list" role="list">
                {filteredLegacy.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    role="listitem"
                    className="codex-run-item"
                    onClick={() => {
                      selectLegacyConversation(item);
                      onCloseMobile();
                    }}
                  >
                    <History
                      size={13}
                      className="codex-thread-item__icon"
                      aria-hidden="true"
                    />
                    <span className="codex-thread-item__body">
                      <span className="codex-thread-item__title">
                        {item.title || 'Saved conversation'}
                      </span>
                      <span className="codex-thread-item__meta mono">
                        {formatRelativeTime(item.timestamp)}
                      </span>
                    </span>
                  </button>
                ))}
              </div>
            ) : null}
          </section>
        ) : null}
      </div>

      {/* Footer Status & Controls */}
      <div className="codex-rail__footer">
        <div className="codex-rail__env">
          <StatusPill status={backendStatus} />
          {gitStatus.branch ? (
            <span className="codex-branch-pill mono" title="Current Git branch">
              <GitBranch size={12} aria-hidden="true" />
              <span>{gitStatus.branch}</span>
            </span>
          ) : null}
        </div>

        <div className="codex-rail__footer-btns">
          <button
            type="button"
            className="btn-ghost btn-sm codex-rail__footer-btn"
            onClick={() => {
              onCloseMobile();
              setSettingsOpen(true);
            }}
          >
            <Settings size={14} aria-hidden="true" />
            <span>Models &amp; API</span>
          </button>

          <button
            type="button"
            className="btn-ghost btn-sm btn-icon"
            title={
              theme === 'dark'
                ? 'Switch to Frosted Ice (Light)'
                : 'Switch to Obsidian Glass (Dark)'
            }
            aria-label="Toggle theme"
            onClick={toggleTheme}
          >
            {theme === 'dark' ? (
              <Sun size={14} aria-hidden="true" />
            ) : (
              <Moon size={14} aria-hidden="true" />
            )}
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Sticky Glass Rail */}
      <GlassSurface
        tier={1}
        as="aside"
        className="codex-rail"
        aria-label="Threads and runs sidebar"
      >
        {renderContent(false)}
      </GlassSurface>

      {/* Mobile Slide-Over Drawer */}
      {mobileOpen ? (
        <div
          className="mobile-drawer-backdrop"
          role="presentation"
          onClick={(e) => {
            if (e.target === e.currentTarget) onCloseMobile();
          }}
        >
          <GlassSurface
            tier={3}
            as="aside"
            role="dialog"
            aria-modal="true"
            aria-label="Threads drawer"
            className="mobile-drawer"
          >
            {renderContent(true)}
          </GlassSurface>
        </div>
      ) : null}
    </>
  );
}
