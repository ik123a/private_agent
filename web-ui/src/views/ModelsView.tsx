import { useMemo } from 'react';
import {
  Cpu,
  EyeOff,
  HardDrive,
  Layers,
  Moon,
  RotateCcw,
  ShieldCheck,
  Sun,
} from 'lucide-react';
import { StatusPill } from '../components/StatusPill';
import { VRAM_BUDGET_GB } from '../data/seed';
import { useStudioStore } from '../state/useStudioStore';
import type { AuditRetention, GlassDepth, ThemeMode } from '../types/workspace';

const RETENTION_OPTIONS: { id: AuditRetention; label: string }[] = [
  { id: 'session', label: 'Session Only' },
  { id: '7d', label: '7 Days' },
  { id: '30d', label: '30 Days' },
];

const DEPTH_OPTIONS: { id: GlassDepth; label: string }[] = [
  { id: 'subtle', label: 'Subtle' },
  { id: 'balanced', label: 'Balanced' },
  { id: 'deep', label: 'Deep' },
];

function formatContextWindow(ctx: number): string {
  if (ctx >= 1024) {
    return `${Math.round(ctx / 1024)}k ctx`;
  }
  return `${ctx} ctx`;
}

export function ModelsView() {
  const {
    state,
    loadedModels,
    toggleModelLoad,
    updatePrivacy,
    resetWorkspaceData,
  } = useStudioStore();

  const { privacy } = state;

  const allocatedVram = useMemo(
    () => loadedModels.reduce((sum, model) => sum + model.vramGb, 0),
    [loadedModels],
  );

  const vramRatio = Math.min(1, Math.max(0, allocatedVram / VRAM_BUDGET_GB));

  return (
    <section className="view-layout models-view" aria-label="Models and Privacy">
      {/* Header */}
      <header className="view-header">
        <div className="view-header__title-group">
          <h1>Models &amp; Privacy</h1>
          <p className="view-header__subtitle">
            Local model residency, unified VRAM budget, and privacy boundaries
          </p>
        </div>
        <div className="view-header__actions">
          <StatusPill
            status={privacy.airGappedMode ? 'air_gapped' : 'hybrid'}
          />
        </div>
      </header>

      {/* Responsive 2-Column Grid */}
      <div className="models-grid">
        {/* Left Column: VRAM Budget + Local Model Registry */}
        <div className="models-column">
          <article
            className="glass-card vram-card"
            aria-label="VRAM Budget Visualizer"
          >
            <div className="vram-card__head">
              <div className="vram-card__title-wrap">
                <HardDrive size={18} className="vram-card__icon" aria-hidden="true" />
                <div>
                  <h2>Unified VRAM Budget</h2>
                  <p className="vram-card__sub">
                    {loadedModels.length} of {state.models.length} local models
                    active in memory
                  </p>
                </div>
              </div>
              <div className="vram-card__readout mono">
                {allocatedVram.toFixed(1)} / {VRAM_BUDGET_GB.toFixed(1)} GB
              </div>
            </div>

            <div
              className="vram-bar"
              role="progressbar"
              aria-label="Allocated VRAM"
              aria-valuemin={0}
              aria-valuemax={VRAM_BUDGET_GB}
              aria-valuenow={Number(allocatedVram.toFixed(1))}
            >
              <div
                className="vram-bar__fill"
                style={{ transform: `scaleX(${vramRatio})` }}
              />
            </div>

            <div className="vram-card__footer">
              <span>
                Available headroom:{' '}
                <strong className="mono">
                  {Math.max(0, VRAM_BUDGET_GB - allocatedVram).toFixed(1)} GB
                </strong>
              </span>
              <span className="mono">{Math.round(vramRatio * 100)}% allocated</span>
            </div>
          </article>

          <div className="models-list" role="list" aria-label="Local models">
            {state.models.map((model) => {
              const isLoaded = model.status === 'loaded';
              return (
                <article
                  key={model.id}
                  role="listitem"
                  className={`glass-card glass-card--interactive model-card ${
                    isLoaded ? 'glass-card--selected' : ''
                  }`}
                >
                  <div className="model-card__top">
                    <div className="model-card__identity">
                      <div className="model-card__title-row">
                        <Cpu size={16} className="model-card__icon" aria-hidden="true" />
                        <h2>{model.name}</h2>
                      </div>
                      <span className="model-card__family">{model.family}</span>
                    </div>
                    <StatusPill status={model.status} />
                  </div>

                  <p className="model-card__desc">{model.description}</p>

                  <div className="model-card__specs">
                    <span className="model-spec mono">{model.quantization}</span>
                    <span className="model-spec mono">
                      {model.vramGb.toFixed(1)} GB
                    </span>
                    <span className="model-spec mono">
                      {formatContextWindow(model.contextWindow)}
                    </span>
                    <span className="model-spec mono">
                      {model.tokensPerSec.toFixed(1)} tok/s
                    </span>
                  </div>

                  <div className="model-card__actions">
                    <button
                      type="button"
                      className={isLoaded ? 'btn-ghost' : 'btn-primary'}
                      aria-pressed={isLoaded}
                      onClick={() => toggleModelLoad(model.id)}
                    >
                      {isLoaded ? 'Unload' : 'Load'}
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        </div>

        {/* Right Column: Privacy & Interface Controls */}
        <div className="models-column">
          <article
            className="glass-card privacy-panel"
            aria-label="Privacy and Interface Controls"
          >
            <div className="privacy-panel__head">
              <h2>Privacy &amp; Interface Controls</h2>
              <p className="privacy-panel__sub">
                Enforce air-gapped execution, trace scrubbing, and glass surface
                depth across all views.
              </p>
            </div>

            {/* Air-Gapped Mode Switch */}
            <div className="control-row">
              <div className="control-row__info">
                <div className="control-row__title-line">
                  <ShieldCheck size={16} className="control-row__icon" aria-hidden="true" />
                  <h3>Air-Gapped Mode</h3>
                </div>
                <p className="control-row__desc">
                  Locks off Web Grounding in Workspace so all inference stays
                  strictly on-device.
                </p>
              </div>
              <button
                type="button"
                className={`switch-btn ${
                  privacy.airGappedMode ? 'switch-btn--on' : ''
                }`}
                aria-pressed={privacy.airGappedMode}
                aria-label="Air-Gapped Mode"
                onClick={() =>
                  updatePrivacy({ airGappedMode: !privacy.airGappedMode })
                }
              >
                <span className="switch-btn__track" aria-hidden="true">
                  <span className="switch-btn__thumb" />
                </span>
                <span className="switch-btn__label">
                  {privacy.airGappedMode ? 'On' : 'Off'}
                </span>
              </button>
            </div>

            {/* PII Redaction Switch */}
            <div className="control-row">
              <div className="control-row__info">
                <div className="control-row__title-line">
                  <EyeOff size={16} className="control-row__icon" aria-hidden="true" />
                  <h3>PII Redaction</h3>
                </div>
                <p className="control-row__desc">
                  Masks email addresses, Bearer tokens, and API keys inside
                  live trace cards and exported JSON bundles.
                </p>
              </div>
              <button
                type="button"
                className={`switch-btn ${
                  privacy.piiRedaction ? 'switch-btn--on' : ''
                }`}
                aria-pressed={privacy.piiRedaction}
                aria-label="PII Redaction"
                onClick={() =>
                  updatePrivacy({ piiRedaction: !privacy.piiRedaction })
                }
              >
                <span className="switch-btn__track" aria-hidden="true">
                  <span className="switch-btn__thumb" />
                </span>
                <span className="switch-btn__label">
                  {privacy.piiRedaction ? 'On' : 'Off'}
                </span>
              </button>
            </div>

            {/* Audit Retention Selector */}
            <div className="control-block">
              <div className="control-block__head">
                <h3>Audit Retention</h3>
                <span className="control-block__hint">
                  Local trace retention window
                </span>
              </div>
              <div
                className="segmented-group"
                role="group"
                aria-label="Audit Retention"
              >
                {RETENTION_OPTIONS.map((opt) => {
                  const active = privacy.auditRetention === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      className={`segmented-btn ${
                        active ? 'segmented-btn--active' : ''
                      }`}
                      aria-pressed={active}
                      onClick={() => updatePrivacy({ auditRetention: opt.id })}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Theme Segmented Toggle */}
            <div className="control-block">
              <div className="control-block__head">
                <h3>Theme</h3>
                <span className="control-block__hint">
                  Atmospheric glass surface palette
                </span>
              </div>
              <div className="segmented-group" role="group" aria-label="Theme">
                <button
                  type="button"
                  className={`segmented-btn ${
                    privacy.theme === 'dark' ? 'segmented-btn--active' : ''
                  }`}
                  aria-pressed={privacy.theme === 'dark'}
                  onClick={() => updatePrivacy({ theme: 'dark' as ThemeMode })}
                >
                  <Moon size={14} aria-hidden="true" />
                  <span>Obsidian Glass</span>
                </button>
                <button
                  type="button"
                  className={`segmented-btn ${
                    privacy.theme === 'light' ? 'segmented-btn--active' : ''
                  }`}
                  aria-pressed={privacy.theme === 'light'}
                  onClick={() => updatePrivacy({ theme: 'light' as ThemeMode })}
                >
                  <Sun size={14} aria-hidden="true" />
                  <span>Frosted Ice</span>
                </button>
              </div>
            </div>

            {/* Glass Depth Segmented Toggle */}
            <div className="control-block">
              <div className="control-block__head">
                <h3>Glass Depth</h3>
                <span className="control-block__hint">
                  Adjusts backdrop blur intensity
                </span>
              </div>
              <div
                className="segmented-group"
                role="group"
                aria-label="Glass Depth"
              >
                {DEPTH_OPTIONS.map((opt) => {
                  const active = privacy.glassDepth === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      className={`segmented-btn ${
                        active ? 'segmented-btn--active' : ''
                      }`}
                      aria-pressed={active}
                      onClick={() => updatePrivacy({ glassDepth: opt.id })}
                    >
                      <Layers size={14} aria-hidden="true" />
                      <span>{opt.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Reset Workspace Data */}
            <div className="privacy-panel__reset">
              <div className="privacy-panel__reset-copy">
                <h3>Reset Workspace Data</h3>
                <p>
                  Clears local modifications and restores the default sessions,
                  runs, Knowledge Vault notes, and model allocations.
                </p>
              </div>
              <button
                type="button"
                className="btn-danger"
                onClick={resetWorkspaceData}
              >
                <RotateCcw size={15} aria-hidden="true" />
                <span>Reset Workspace Data</span>
              </button>
            </div>
          </article>
        </div>
      </div>
    </section>
  );
}
