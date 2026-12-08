import React, { useEffect } from 'react';
import {
  Activity,
  ArrowUp,
  Download,
  FileCode2,
  Folder,
  GitCompare,
  Plus,
  RefreshCw,
  X,
} from 'lucide-react';
import { useHarnessStore } from '../state/useHarnessStore';
import type { InspectorTab } from '../types/harness';
import { GlassSurface } from './GlassSurface';
import { StatusPill } from './StatusPill';

const TABS: { id: InspectorTab; label: string; icon: React.ReactNode }[] = [
  { id: 'diff', label: 'Diff', icon: <GitCompare size={14} aria-hidden="true" /> },
  { id: 'files', label: 'Files', icon: <Folder size={14} aria-hidden="true" /> },
  { id: 'trace', label: 'Trace', icon: <Activity size={14} aria-hidden="true" /> },
];

export function WorkbenchDrawer() {
  const {
    inspectorOpen,
    inspectorTab,
    gitStatus,
    gitDiff,
    workspaceDir,
    previewFile,
    activeThread,
    activeRunProjection,
    activeRunChildren,
    activeRunEvidence,
    setInspectorOpen,
    setInspectorTab,
    refreshGit,
    browseWorkspacePath,
    openFilePreview,
    closeFilePreview,
    attachWorkspaceFile,
    exportRunTrace,
  } = useHarnessStore();

  useEffect(() => {
    if (!inspectorOpen) return undefined;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && window.innerWidth < 1240) {
        setInspectorOpen(false);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [inspectorOpen, setInspectorOpen]);

  if (!inspectorOpen) return null;

  const statusLines = gitStatus.status
    ? gitStatus.status
        .split('\n')
        .map((line) => line.trimEnd())
        .filter(Boolean)
    : [];

  const renderDiffTab = () => (
    <div className="workbench-pane">
      <div className="workbench-pane__head">
        <span className="workbench-pane__title">
          Working Tree ({statusLines.length} changed)
        </span>
        <button
          type="button"
          className="btn-ghost btn-sm btn-icon"
          title="Refresh Git Diff"
          aria-label="Refresh Git Diff"
          onClick={() => void refreshGit()}
        >
          <RefreshCw size={13} aria-hidden="true" />
        </button>
      </div>

      {statusLines.length > 0 ? (
        <div className="workbench-status-list">
          {statusLines.slice(0, 30).map((line, i) => {
            const code = line.slice(0, 2).trim() || 'M';
            const filePath = line.slice(3).trim();
            return (
              <div key={`${filePath}-${i}`} className="workbench-status-row">
                <span className="workbench-status-code mono">{code}</span>
                <button
                  type="button"
                  className="workbench-status-file mono"
                  onClick={() => {
                    setInspectorTab('files');
                    void openFilePreview(filePath);
                  }}
                >
                  {filePath}
                </button>
                <button
                  type="button"
                  className="btn-ghost btn-sm btn-icon"
                  title={`Attach ${filePath}`}
                  aria-label={`Attach ${filePath}`}
                  onClick={() => attachWorkspaceFile(filePath)}
                >
                  <Plus size={12} aria-hidden="true" />
                </button>
              </div>
            );
          })}
        </div>
      ) : (
        <p className="workbench-empty">Working tree is clean or Git unavailable.</p>
      )}

      {activeRunEvidence.length > 0 ? (
        <div className="workbench-section">
          <div className="workbench-pane__head">
            <span className="workbench-pane__title">
              Run Workspace Evidence ({activeRunEvidence.length})
            </span>
          </div>
          {activeRunEvidence.map((ev) => (
            <div key={ev.path} className="workbench-evidence-card">
              <div className="workbench-evidence-card__path mono">
                {ev.path}
              </div>
              <pre className="workbench-diff-pre">
                <code>{ev.content}</code>
              </pre>
            </div>
          ))}
        </div>
      ) : null}

      <div className="workbench-section">
        <div className="workbench-pane__head">
          <span className="workbench-pane__title">Unified Git Diff</span>
        </div>
        {gitDiff ? (
          <pre className="workbench-diff-pre">
            <code>
              {gitDiff.slice(0, 12000).split('\n').map((line, idx) => {
                const cls = line.startsWith('+')
                  ? 'diff-line diff-line--add'
                  : line.startsWith('-')
                    ? 'diff-line diff-line--del'
                    : line.startsWith('@@')
                      ? 'diff-line diff-line--hunk'
                      : 'diff-line';
                return (
                  <span key={idx} className={cls}>
                    {line}
                    {'\n'}
                  </span>
                );
              })}
            </code>
          </pre>
        ) : (
          <p className="workbench-empty">No unstaged diff hunks.</p>
        )}
      </div>
    </div>
  );

  const renderFilesTab = () => (
    <div className="workbench-pane">
      <div className="workbench-pane__head">
        <span className="workbench-pane__title mono">
          {workspaceDir?.path === '.' || !workspaceDir?.path
            ? 'Workspace Root'
            : workspaceDir.path}
        </span>
        <div className="workbench-pane__actions">
          {workspaceDir?.parent !== null && workspaceDir?.parent !== undefined ? (
            <button
              type="button"
              className="btn-ghost btn-sm btn-icon"
              aria-label="Parent directory"
              onClick={() => void browseWorkspacePath(workspaceDir.parent!)}
            >
              <ArrowUp size={13} aria-hidden="true" />
            </button>
          ) : null}
          <button
            type="button"
            className="btn-ghost btn-sm btn-icon"
            aria-label="Refresh files"
            onClick={() => void browseWorkspacePath(workspaceDir?.path || '.')}
          >
            <RefreshCw size={13} aria-hidden="true" />
          </button>
        </div>
      </div>

      {previewFile ? (
        <div className="workbench-preview">
          <div className="workbench-preview__head">
            <span className="mono">{previewFile.path}</span>
            <div className="workbench-pane__actions">
              <button
                type="button"
                className="btn-primary btn-sm"
                onClick={() => attachWorkspaceFile(previewFile.path)}
              >
                <Plus size={12} aria-hidden="true" />
                <span>Attach</span>
              </button>
              <button
                type="button"
                className="btn-ghost btn-sm btn-icon"
                aria-label="Close file preview"
                onClick={closeFilePreview}
              >
                <X size={13} aria-hidden="true" />
              </button>
            </div>
          </div>
          <pre className="workbench-diff-pre">
            <code>{previewFile.content}</code>
          </pre>
        </div>
      ) : null}

      {workspaceDir ? (
        <div className="workbench-files-list">
          {workspaceDir.entries.map((entry) => {
            const rel =
              workspaceDir.path === '.' || !workspaceDir.path
                ? entry.name
                : `${workspaceDir.path}/${entry.name}`;
            const attached = activeThread.attachedFiles.includes(rel);
            return (
              <div key={rel} className="workbench-file-row">
                <button
                  type="button"
                  className="workbench-file-row__btn"
                  onClick={() =>
                    entry.directory
                      ? void browseWorkspacePath(rel)
                      : void openFilePreview(rel)
                  }
                >
                  {entry.directory ? (
                    <Folder size={14} className="workbench-file-icon--dir" aria-hidden="true" />
                  ) : (
                    <FileCode2 size={14} className="workbench-file-icon--file" aria-hidden="true" />
                  )}
                  <span className="mono">{entry.name}</span>
                </button>
                {!entry.directory ? (
                  <button
                    type="button"
                    className={`btn-ghost btn-sm ${
                      attached ? 'workbench-attached-btn' : ''
                    }`}
                    disabled={attached}
                    onClick={() => attachWorkspaceFile(rel)}
                  >
                    {attached ? 'Attached' : 'Attach'}
                  </button>
                ) : null}
              </div>
            );
          })}
        </div>
      ) : (
        <p className="workbench-empty">
          Connect to the FastAPI backend to browse workspace files.
        </p>
      )}
    </div>
  );

  const renderTraceTab = () => {
    const run = activeRunProjection?.run;
    const toolSteps = activeRunProjection
      ? [...activeRunProjection.tools.values()]
      : [];

    return (
      <div className="workbench-pane">
        <div className="workbench-pane__head">
          <span className="workbench-pane__title">Execution Trace</span>
          <button
            type="button"
            className="btn-ghost btn-sm"
            onClick={() => exportRunTrace(run?.id)}
          >
            <Download size={13} aria-hidden="true" />
            <span>Export JSON</span>
          </button>
        </div>

        {run ? (
          <div className="workbench-trace">
            <div className="workbench-trace__stats">
              <div className="workbench-stat-card glass-surface glass-2">
                <span className="workbench-stat-card__label">State</span>
                <StatusPill status={run.state} />
              </div>
              <div className="workbench-stat-card glass-surface glass-2">
                <span className="workbench-stat-card__label">Model Calls</span>
                <span className="workbench-stat-card__val mono">
                  {run.model_calls ?? 0} / {run.max_model_calls ?? 12}
                </span>
              </div>
              <div className="workbench-stat-card glass-surface glass-2">
                <span className="workbench-stat-card__label">Tool Calls</span>
                <span className="workbench-stat-card__val mono">
                  {run.tool_calls ?? 0} / {run.max_tool_calls ?? 10}
                </span>
              </div>
              <div className="workbench-stat-card glass-surface glass-2">
                <span className="workbench-stat-card__label">Stream</span>
                <span className="workbench-stat-card__val mono">
                  {activeRunProjection.connection}
                </span>
              </div>
            </div>

            {toolSteps.length > 0 ? (
              <div className="workbench-section">
                <span className="workbench-pane__title">
                  Tool Observations ({toolSteps.length})
                </span>
                {toolSteps.map((step) => (
                  <div key={step.id} className="workbench-evidence-card">
                    <div className="workbench-trace-step-head">
                      <span className="mono">{step.name}</span>
                      <StatusPill status={step.status} />
                    </div>
                    {step.output ? (
                      <pre className="workbench-diff-pre">
                        <code>{JSON.stringify(step.output, null, 2)}</code>
                      </pre>
                    ) : null}
                  </div>
                ))}
              </div>
            ) : null}

            {activeRunChildren.length > 0 ? (
              <div className="workbench-section">
                <span className="workbench-pane__title">
                  Child Subagents ({activeRunChildren.length})
                </span>
                {activeRunChildren.map((child) => (
                  <div key={child.id} className="workbench-evidence-card">
                    <div className="workbench-trace-step-head">
                      <span className="mono">{child.id.slice(0, 8)}</span>
                      <StatusPill status={child.state} />
                    </div>
                    <p className="workbench-child-goal">{child.goal}</p>
                  </div>
                ))}
              </div>
            ) : null}
          </div>
        ) : (
          <div className="workbench-trace">
            <p className="workbench-empty">
              Select a Durable Run in the sidebar or switch mode to{' '}
              <strong>Task Run</strong> / <strong>Plan</strong> to inspect live
              SSE execution steps, tool budgets, and subagent traces.
            </p>
            <div className="workbench-evidence-card">
              <span className="mono">
                Active Thread: {activeThread.title} ({activeThread.messages.length}{' '}
                messages)
              </span>
            </div>
          </div>
        )}
      </div>
    );
  };

  return (
    <div
      className="codex-workbench-wrap"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) setInspectorOpen(false);
      }}
    >
      <GlassSurface
        tier={2}
        as="aside"
        className="codex-workbench"
        aria-label="Workbench inspector"
      >
      <div className="codex-workbench__head">
        <div className="codex-workbench__tabs" role="tablist">
          {TABS.map((tab) => {
            const active = inspectorTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={active}
                className={`codex-workbench__tab ${
                  active ? 'codex-workbench__tab--active' : ''
                }`}
                onClick={() => setInspectorTab(tab.id)}
              >
                {tab.icon}
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        <button
          type="button"
          className="btn-ghost btn-sm btn-icon"
          aria-label="Close workbench inspector"
          onClick={() => setInspectorOpen(false)}
        >
          <X size={15} aria-hidden="true" />
        </button>
      </div>

      <div className="codex-workbench__body">
        {inspectorTab === 'diff'
          ? renderDiffTab()
          : inspectorTab === 'files'
            ? renderFilesTab()
            : renderTraceTab()}
      </div>
    </GlassSurface>
    </div>
  );
}
