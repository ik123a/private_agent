import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Check,
  Clock,
  Download,
  Gauge,
  Pause,
  RotateCcw,
  Search,
  ShieldAlert,
  X,
} from 'lucide-react';
import { EmptyState } from '../components/EmptyState';
import { GlassSurface } from '../components/GlassSurface';
import { StatusPill } from '../components/StatusPill';
import { buildRedactedTraceObject, redactPii } from '../data/seed';
import { useStudioStore } from '../state/useStudioStore';
import type { RunRecord, RunStatus } from '../types/workspace';

type StatusFilter = 'all' | RunStatus;

const STATUS_FILTERS: { id: StatusFilter; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'running', label: 'Running' },
  { id: 'awaiting_approval', label: 'Awaiting Approval' },
  { id: 'completed', label: 'Completed' },
  { id: 'failed', label: 'Failed' },
];

function computeMedian(values: number[]): number {
  if (values.length === 0) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  if (sorted.length % 2 === 0) {
    return Math.round((sorted[mid - 1] + sorted[mid]) / 2);
  }
  return Math.round(sorted[mid]);
}

function formatTimeStamp(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString([], {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function RunsView() {
  const {
    state,
    selectedRunId,
    setSelectedRunId,
    approveRun,
    pauseRun,
    retryRun,
    exportRunTrace,
    exportLatestTrace,
  } = useStudioStore();

  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
  const [searchQuery, setSearchQuery] = useState('');

  const triggerElementRef = useRef<HTMLElement | null>(null);
  const drawerCloseBtnRef = useRef<HTMLButtonElement | null>(null);
  const wasOpenRef = useRef(false);

  const selectedRun: RunRecord | null = useMemo(() => {
    if (!selectedRunId) return null;
    return state.runs.find((r) => r.id === selectedRunId) ?? null;
  }, [selectedRunId, state.runs]);

  // Focus & Escape handling for .inspector-drawer
  useEffect(() => {
    if (selectedRun) {
      wasOpenRef.current = true;
      const timer = window.setTimeout(() => {
        drawerCloseBtnRef.current?.focus();
      }, 15);
      const handleKeyDown = (event: KeyboardEvent) => {
        if (event.key === 'Escape') {
          event.preventDefault();
          setSelectedRunId(null);
        }
      };
      window.addEventListener('keydown', handleKeyDown);
      return () => {
        window.clearTimeout(timer);
        window.removeEventListener('keydown', handleKeyDown);
      };
    }

    if (wasOpenRef.current) {
      wasOpenRef.current = false;
      const prev = triggerElementRef.current;
      triggerElementRef.current = null;
      if (prev && document.contains(prev)) {
        prev.focus();
      }
    }
    return undefined;
  }, [selectedRun, setSelectedRunId]);

  // Summary KPIs
  const kpis = useMemo(() => {
    const activeRuns = state.runs.filter((r) => r.status === 'running').length;
    const approvalQueue = state.runs.filter(
      (r) => r.status === 'awaiting_approval',
    ).length;
    const medianLatency = computeMedian(state.runs.map((r) => r.durationMs));
    const avgThroughput =
      state.runs.length > 0
        ? state.runs.reduce((sum, r) => sum + r.tokensPerSec, 0) /
          state.runs.length
        : 0;

    return {
      activeRuns,
      approvalQueue,
      medianLatency,
      avgThroughput,
    };
  }, [state.runs]);

  const mask = (text?: string) => {
    if (!text) return '';
    return state.privacy.piiRedaction ? redactPii(text) : text;
  };

  const filteredRuns = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return state.runs.filter((run) => {
      if (statusFilter !== 'all' && run.status !== statusFilter) {
        return false;
      }
      if (!q) return true;
      const displayTitle = state.privacy.piiRedaction
        ? redactPii(run.title)
        : run.title;
      const displaySessionTitle = state.privacy.piiRedaction
        ? redactPii(run.sessionTitle)
        : run.sessionTitle;
      return (
        run.id.toLowerCase().includes(q) ||
        displayTitle.toLowerCase().includes(q) ||
        displaySessionTitle.toLowerCase().includes(q) ||
        run.modelName.toLowerCase().includes(q)
      );
    });
  }, [searchQuery, state.privacy.piiRedaction, state.runs, statusFilter]);

  const openInspector = (runId: string, triggerEl: HTMLElement | null) => {
    triggerElementRef.current = triggerEl;
    setSelectedRunId(runId);
  };

  const closeInspector = () => {
    setSelectedRunId(null);
  };

  const redactedSelectedTrace = useMemo(() => {
    if (!selectedRun) return '';
    return buildRedactedTraceObject(selectedRun, state.privacy.piiRedaction)
      .tracePayload;
  }, [selectedRun, state.privacy.piiRedaction]);

  return (
    <section className="view-layout runs-view" aria-label="Runs and Telemetry">
      {/* Header */}
      <header className="view-header">
        <div className="view-header__title-group">
          <h1>Runs &amp; Telemetry</h1>
          <p className="view-header__subtitle">
            Durable execution ledger, approval gates, and local token throughput
          </p>
        </div>
        <div className="view-header__actions">
          <button
            type="button"
            className="btn-ghost"
            onClick={exportLatestTrace}
          >
            <Download size={16} aria-hidden="true" />
            <span>Export Latest Trace</span>
          </button>
        </div>
      </header>

      {/* Summary KPI Glass Strip */}
      <div className="runs-kpi-grid" role="region" aria-label="Telemetry summary">
        <article className="glass-card runs-kpi-card">
          <div className="runs-kpi-card__head">
            <span className="runs-kpi-card__label">Active Runs</span>
            <Activity size={16} className="runs-kpi-card__icon" aria-hidden="true" />
          </div>
          <div className="runs-kpi-card__value mono">{kpis.activeRuns}</div>
          <div className="runs-kpi-card__hint">Streaming local inference</div>
        </article>

        <article className="glass-card runs-kpi-card">
          <div className="runs-kpi-card__head">
            <span className="runs-kpi-card__label">Median Latency</span>
            <Clock size={16} className="runs-kpi-card__icon" aria-hidden="true" />
          </div>
          <div className="runs-kpi-card__value mono">
            {kpis.medianLatency} ms
          </div>
          <div className="runs-kpi-card__hint">Across {state.runs.length} recorded runs</div>
        </article>

        <article className="glass-card runs-kpi-card">
          <div className="runs-kpi-card__head">
            <span className="runs-kpi-card__label">Avg Throughput</span>
            <Gauge size={16} className="runs-kpi-card__icon" aria-hidden="true" />
          </div>
          <div className="runs-kpi-card__value mono">
            {kpis.avgThroughput.toFixed(1)} tok/s
          </div>
          <div className="runs-kpi-card__hint">Local decode speed</div>
        </article>

        <article className="glass-card runs-kpi-card">
          <div className="runs-kpi-card__head">
            <span className="runs-kpi-card__label">Approval Queue</span>
            <ShieldAlert size={16} className="runs-kpi-card__icon" aria-hidden="true" />
          </div>
          <div className="runs-kpi-card__value mono">{kpis.approvalQueue}</div>
          <div className="runs-kpi-card__hint">Awaiting human gate</div>
        </article>
      </div>

      {/* Filter Toolbar */}
      <GlassSurface tier={1} className="runs-toolbar">
        <div
          className="runs-toolbar__chips"
          role="group"
          aria-label="Filter runs by status"
        >
          {STATUS_FILTERS.map((chip) => {
            const active = statusFilter === chip.id;
            return (
              <button
                key={chip.id}
                type="button"
                className={`filter-chip ${active ? 'filter-chip--active' : ''}`}
                aria-pressed={active}
                onClick={() => setStatusFilter(chip.id)}
              >
                {chip.label}
              </button>
            );
          })}
        </div>

        <div className="runs-toolbar__search">
          <Search
            size={15}
            className="runs-toolbar__search-icon"
            aria-hidden="true"
          />
          <input
            type="search"
            className="glass-input runs-toolbar__search-input"
            placeholder="Search run ID, title, or model…"
            aria-label="Search runs"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>
      </GlassSurface>

      {/* Run Ledger */}
      {filteredRuns.length === 0 ? (
        <EmptyState
          icon={<Activity size={22} />}
          title="No matching runs"
          description="No execution traces matched your active status filter or search query."
          actionLabel="Clear filters"
          onAction={() => {
            setStatusFilter('all');
            setSearchQuery('');
          }}
        />
      ) : (
        <div className="runs-ledger" role="list" aria-label="Execution runs">
          {filteredRuns.map((run) => {
            const isSelected = run.id === selectedRunId;
            return (
              <article
                key={run.id}
                role="listitem"
                className={`glass-card glass-card--interactive runs-row ${
                  isSelected ? 'glass-card--selected' : ''
                }`}
              >
                <div className="runs-row__primary">
                  <div className="runs-row__id-line">
                    <span className="runs-row__id mono">{run.id}</span>
                    <StatusPill status={run.status} />
                  </div>
                  <h2 className="runs-row__title">{mask(run.title)}</h2>
                  <p className="runs-row__session">
                    {mask(run.sessionTitle)} ·{' '}
                    <span className="mono">{run.modelName}</span>
                  </p>
                </div>

                <div className="runs-row__metrics">
                  <div className="runs-row__metric">
                    <span className="runs-row__metric-label">Latency</span>
                    <span className="runs-row__metric-val mono">
                      {run.durationMs} ms
                    </span>
                  </div>
                  <div className="runs-row__metric">
                    <span className="runs-row__metric-label">Throughput</span>
                    <span className="runs-row__metric-val mono">
                      {run.tokensPerSec.toFixed(1)} tok/s
                    </span>
                  </div>
                  <div className="runs-row__metric">
                    <span className="runs-row__metric-label">Steps</span>
                    <span className="runs-row__metric-val mono">
                      {run.steps.length}
                    </span>
                  </div>
                </div>

                <div className="runs-row__actions">
                  {run.status === 'awaiting_approval' ? (
                    <button
                      type="button"
                      className="btn-primary btn-sm"
                      onClick={() => approveRun(run.id)}
                    >
                      <Check size={14} aria-hidden="true" />
                      <span>Approve</span>
                    </button>
                  ) : null}
                  {run.status === 'failed' ? (
                    <button
                      type="button"
                      className="btn-primary btn-sm"
                      onClick={() => retryRun(run.id)}
                    >
                      <RotateCcw size={14} aria-hidden="true" />
                      <span>Retry</span>
                    </button>
                  ) : null}
                  <button
                    type="button"
                    className="btn-ghost btn-sm"
                    aria-expanded={isSelected}
                    onClick={(e) => openInspector(run.id, e.currentTarget)}
                  >
                    <span>Inspect</span>
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* Slide-in / Overlay Run Inspector Drawer */}
      {selectedRun ? (
        <div
          className="inspector-backdrop"
          role="presentation"
          onClick={(e) => {
            if (e.target === e.currentTarget) {
              closeInspector();
            }
          }}
        >
          <GlassSurface
            tier={2}
            as="aside"
            role="dialog"
            aria-modal="true"
            aria-label={`Run Inspector for ${selectedRun.id}`}
            className="inspector-drawer inspector-drawer--open"
          >
            <div className="inspector-drawer__header">
              <div className="inspector-drawer__title-group">
                <span className="inspector-drawer__id mono">
                  {selectedRun.id}
                </span>
                <h2>{mask(selectedRun.title)}</h2>
              </div>
              <button
                ref={drawerCloseBtnRef}
                type="button"
                className="btn-ghost btn-icon"
                aria-label="Close Run Inspector"
                onClick={closeInspector}
              >
                <X size={18} aria-hidden="true" />
              </button>
            </div>

            <div className="inspector-drawer__meta">
              <StatusPill status={selectedRun.status} />
              <span className="inspector-drawer__meta-item mono">
                {selectedRun.modelName}
              </span>
              <span className="inspector-drawer__meta-item mono">
                {formatTimeStamp(selectedRun.startedAt)}
              </span>
            </div>

            <div className="inspector-drawer__stats">
              <div className="inspector-stat">
                <span className="inspector-stat__label">Duration</span>
                <span className="inspector-stat__value mono">
                  {selectedRun.durationMs} ms
                </span>
              </div>
              <div className="inspector-stat">
                <span className="inspector-stat__label">Speed</span>
                <span className="inspector-stat__value mono">
                  {selectedRun.tokensPerSec.toFixed(1)} tok/s
                </span>
              </div>
              <div className="inspector-stat">
                <span className="inspector-stat__label">Tokens</span>
                <span className="inspector-stat__value mono">
                  {selectedRun.totalTokens}
                </span>
              </div>
            </div>

            {/* Action Controls */}
            <div className="inspector-drawer__actions">
              {selectedRun.status === 'awaiting_approval' ? (
                <button
                  type="button"
                  className="btn-primary"
                  onClick={() => approveRun(selectedRun.id)}
                >
                  <Check size={15} aria-hidden="true" />
                  <span>Approve</span>
                </button>
              ) : null}

              {selectedRun.status === 'running' ? (
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => pauseRun(selectedRun.id)}
                >
                  <Pause size={15} aria-hidden="true" />
                  <span>Pause</span>
                </button>
              ) : null}

              {selectedRun.status === 'failed' ||
              selectedRun.status === 'paused' ? (
                <button
                  type="button"
                  className="btn-primary"
                  onClick={() => retryRun(selectedRun.id)}
                >
                  <RotateCcw size={15} aria-hidden="true" />
                  <span>Retry</span>
                </button>
              ) : null}

              <button
                type="button"
                className="btn-ghost"
                onClick={() => exportRunTrace(selectedRun)}
              >
                <Download size={15} aria-hidden="true" />
                <span>Export Trace JSON</span>
              </button>
            </div>

            {selectedRun.errorMessage ? (
              <div className="inspector-drawer__error" role="alert">
                <AlertTriangle size={16} aria-hidden="true" />
                <span>{mask(selectedRun.errorMessage)}</span>
              </div>
            ) : null}

            {/* Step-by-Step Trace */}
            <div className="inspector-drawer__section">
              <div className="inspector-drawer__section-head">
                <h3>Execution Steps</h3>
                {state.privacy.piiRedaction ? (
                  <span className="status-pill status-pill--info">
                    PII Redacted
                  </span>
                ) : null}
              </div>

              <div className="inspector-steps">
                {selectedRun.steps.map((step) => (
                  <div key={step.id} className="trace-step">
                    <div className="trace-step__top">
                      <div className="trace-step__title-wrap">
                        <span className="trace-step__name mono">
                          {step.name}
                        </span>
                        <span className="trace-step__duration mono">
                          {step.durationMs} ms
                        </span>
                      </div>
                      <StatusPill status={step.status} />
                    </div>
                    <p className="trace-step__summary">{mask(step.summary)}</p>
                    {step.inputPreview ? (
                      <div className="trace-step__io">
                        <span className="trace-step__io-label">Input</span>
                        <code className="trace-step__io-code">
                          {mask(step.inputPreview)}
                        </code>
                      </div>
                    ) : null}
                    {step.outputPreview ? (
                      <div className="trace-step__io">
                        <span className="trace-step__io-label">Output</span>
                        <code className="trace-step__io-code">
                          {mask(step.outputPreview)}
                        </code>
                      </div>
                    ) : null}
                  </div>
                ))}
              </div>
            </div>

            {/* Raw / Redacted Trace JSON */}
            <div className="inspector-drawer__section">
              <h3>Trace Payload</h3>
              <pre className="inspector-drawer__json">
                <code>{redactedSelectedTrace}</code>
              </pre>
            </div>
          </GlassSurface>
        </div>
      ) : null}
    </section>
  );
}
