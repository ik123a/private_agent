import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Check,
  Cpu,
  EyeOff,
  KeyRound,
  Layers,
  Moon,
  Search,
  ShieldCheck,
  Sun,
  X,
} from 'lucide-react';
import { useHarnessStore } from '../state/useHarnessStore';
import type { GlassDepth, RoutingPolicy, ThemeMode } from '../types/harness';
import { GlassSurface } from './GlassSurface';
import { StatusPill } from './StatusPill';

const ROUTING_POLICIES: { id: RoutingPolicy; label: string; desc: string }[] = [
  { id: 'local_only', label: 'Local Only', desc: 'Ollama / trusted loopback only' },
  { id: 'balanced', label: 'Balanced', desc: 'Local + configured cloud models' },
  { id: 'nvidia_only', label: 'NVIDIA Only', desc: 'Restrict to NVIDIA NIM models' },
  { id: 'selected_model', label: 'Selected Model', desc: 'Use active selected model only' },
];

export function SettingsModal() {
  const {
    backendStatus,
    models,
    settings,
    selectedModelId,
    theme,
    glassDepth,
    piiRedaction,
    settingsOpen,
    setSettingsOpen,
    setSelectedModelId,
    setTheme,
    setGlassDepth,
    setPiiRedaction,
    updateBackendSettings,
    authenticateWithToken,
  } = useHarnessStore();

  const [modelSearch, setModelSearch] = useState('');
  const [routingPolicy, setRoutingPolicy] = useState<RoutingPolicy>(
    (settings.settingRoutingPolicy as RoutingPolicy) || 'local_only',
  );
  const [nvidiaKey, setNvidiaKey] = useState('');
  const [openaiKey, setOpenaiKey] = useState('');
  const [anthropicKey, setAnthropicKey] = useState('');
  const [apiToken, setApiToken] = useState('');
  const [saving, setSaving] = useState(false);

  const closeRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (settings.settingRoutingPolicy) {
      setRoutingPolicy(settings.settingRoutingPolicy as RoutingPolicy);
    }
  }, [settings.settingRoutingPolicy]);

  useEffect(() => {
    if (!settingsOpen) return undefined;
    const t = window.setTimeout(() => closeRef.current?.focus(), 15);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        setSettingsOpen(false);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.clearTimeout(t);
      window.removeEventListener('keydown', onKey);
    };
  }, [setSettingsOpen, settingsOpen]);

  const filteredModels = useMemo(() => {
    const q = modelSearch.trim().toLowerCase();
    if (!q) return models;
    return models.filter(
      (m) =>
        m.id.toLowerCase().includes(q) ||
        (m.name || '').toLowerCase().includes(q) ||
        (m.provider || '').toLowerCase().includes(q),
    );
  }, [modelSearch, models]);

  if (!settingsOpen) return null;

  const configured = settings.configuredCredentials || {};

  const handleSaveBackend = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const patch: Record<string, unknown> = {
        settingRoutingPolicy: routingPolicy,
      };
      if (nvidiaKey.trim()) patch.settingKeyNvidia = nvidiaKey.trim();
      if (openaiKey.trim()) patch.settingKeyOpenai = openaiKey.trim();
      if (anthropicKey.trim()) patch.settingKeyAnthropic = anthropicKey.trim();
      await updateBackendSettings(patch);
      setNvidiaKey('');
      setOpenaiKey('');
      setAnthropicKey('');
    } finally {
      setSaving(false);
    }
  };

  const handleTokenAuth = async () => {
    if (!apiToken.trim()) return;
    setSaving(true);
    try {
      await authenticateWithToken(apiToken);
      setApiToken('');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="modal-backdrop"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) setSettingsOpen(false);
      }}
    >
      <GlassSurface
        tier={3}
        role="dialog"
        aria-modal="true"
        aria-label="Models, Routing and Settings"
        className="settings-modal"
      >
        <div className="settings-modal__head">
          <div className="settings-modal__title-wrap">
            <h2>Models, Routing &amp; Appearance</h2>
            <StatusPill status={backendStatus} />
          </div>
          <button
            ref={closeRef}
            type="button"
            className="btn-ghost btn-icon btn-sm"
            aria-label="Close settings"
            onClick={() => setSettingsOpen(false)}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <div className="settings-modal__body">
          {/* Section 1: Theme & Glass Depth */}
          <section className="settings-section">
            <h3>Glassmorphism &amp; Privacy</h3>
            <div className="settings-grid-2">
              <div className="settings-block">
                <span className="settings-label">Theme</span>
                <div className="segmented-group" role="group" aria-label="Theme">
                  {(['dark', 'light'] as ThemeMode[]).map((mode) => (
                    <button
                      key={mode}
                      type="button"
                      className={`segmented-btn ${
                        theme === mode ? 'segmented-btn--active' : ''
                      }`}
                      aria-pressed={theme === mode}
                      onClick={() => setTheme(mode)}
                    >
                      {mode === 'dark' ? (
                        <Moon size={13} aria-hidden="true" />
                      ) : (
                        <Sun size={13} aria-hidden="true" />
                      )}
                      <span>
                        {mode === 'dark' ? 'Obsidian Glass' : 'Frosted Ice'}
                      </span>
                    </button>
                  ))}
                </div>
              </div>

              <div className="settings-block">
                <span className="settings-label">Glass Depth</span>
                <div
                  className="segmented-group"
                  role="group"
                  aria-label="Glass Depth"
                >
                  {(['subtle', 'balanced', 'deep'] as GlassDepth[]).map(
                    (depth) => (
                      <button
                        key={depth}
                        type="button"
                        className={`segmented-btn ${
                          glassDepth === depth ? 'segmented-btn--active' : ''
                        }`}
                        aria-pressed={glassDepth === depth}
                        onClick={() => setGlassDepth(depth)}
                      >
                        <Layers size={12} aria-hidden="true" />
                        <span>
                          {depth.charAt(0).toUpperCase() + depth.slice(1)}
                        </span>
                      </button>
                    ),
                  )}
                </div>
              </div>
            </div>

            <div className="settings-toggle-row">
              <div className="settings-toggle-row__copy">
                <EyeOff size={15} aria-hidden="true" />
                <span>Redact PII &amp; keys in exported JSON traces</span>
              </div>
              <button
                type="button"
                className={`switch-btn ${piiRedaction ? 'switch-btn--on' : ''}`}
                aria-pressed={piiRedaction}
                aria-label="PII Redaction"
                onClick={() => setPiiRedaction(!piiRedaction)}
              >
                <span className="switch-btn__track" aria-hidden="true">
                  <span className="switch-btn__thumb" />
                </span>
                <span className="switch-btn__label">
                  {piiRedaction ? 'On' : 'Off'}
                </span>
              </button>
            </div>
          </section>

          {/* Section 2: Routing Policy & Write-only API Keys */}
          <section className="settings-section">
            <h3>Backend Routing &amp; Credentials</h3>
            <form onSubmit={handleSaveBackend} className="settings-form">
              <div className="settings-routing-grid">
                {ROUTING_POLICIES.map((pol) => (
                  <button
                    key={pol.id}
                    type="button"
                    className={`glass-card glass-card--interactive settings-policy-card ${
                      routingPolicy === pol.id ? 'glass-card--selected' : ''
                    }`}
                    aria-pressed={routingPolicy === pol.id}
                    onClick={() => setRoutingPolicy(pol.id)}
                  >
                    <div className="settings-policy-card__head">
                      <ShieldCheck size={14} aria-hidden="true" />
                      <span>{pol.label}</span>
                    </div>
                    <p>{pol.desc}</p>
                  </button>
                ))}
              </div>

              <div className="settings-keys-grid">
                <label className="settings-key-field">
                  <span className="settings-label">
                    NVIDIA API Key{' '}
                    {configured.settingKeyNvidia ? (
                      <em className="settings-configured">Configured</em>
                    ) : null}
                  </span>
                  <input
                    type="password"
                    className="glass-input"
                    placeholder="nvapi-… (leave blank to keep)"
                    value={nvidiaKey}
                    onChange={(e) => setNvidiaKey(e.target.value)}
                  />
                </label>

                <label className="settings-key-field">
                  <span className="settings-label">
                    OpenAI API Key{' '}
                    {configured.settingKeyOpenai ? (
                      <em className="settings-configured">Configured</em>
                    ) : null}
                  </span>
                  <input
                    type="password"
                    className="glass-input"
                    placeholder="sk-… (leave blank to keep)"
                    value={openaiKey}
                    onChange={(e) => setOpenaiKey(e.target.value)}
                  />
                </label>

                <label className="settings-key-field">
                  <span className="settings-label">
                    Anthropic API Key{' '}
                    {configured.settingKeyAnthropic ? (
                      <em className="settings-configured">Configured</em>
                    ) : null}
                  </span>
                  <input
                    type="password"
                    className="glass-input"
                    placeholder="sk-ant-… (leave blank to keep)"
                    value={anthropicKey}
                    onChange={(e) => setAnthropicKey(e.target.value)}
                  />
                </label>
              </div>

              <div className="settings-form__actions">
                <button
                  type="submit"
                  className="btn-primary btn-sm"
                  disabled={saving || backendStatus !== 'connected'}
                >
                  <Check size={14} aria-hidden="true" />
                  <span>Save Backend Settings</span>
                </button>
              </div>
            </form>

            {backendStatus !== 'connected' ? (
              <div className="settings-token-row">
                <KeyRound size={14} aria-hidden="true" />
                <input
                  type="password"
                  className="glass-input"
                  placeholder="Optional PRIVATE_AGENT_API_TOKEN…"
                  aria-label="Backend API access token"
                  value={apiToken}
                  onChange={(e) => setApiToken(e.target.value)}
                />
                <button
                  type="button"
                  className="btn-ghost btn-sm"
                  onClick={() => void handleTokenAuth()}
                >
                  Authenticate
                </button>
              </div>
            ) : null}
          </section>

          {/* Section 3: Live Model Catalog */}
          <section className="settings-section">
            <div className="settings-catalog-head">
              <h3>Available Models ({models.length})</h3>
              <div className="settings-catalog-search">
                <Search size={13} aria-hidden="true" />
                <input
                  type="search"
                  className="glass-input"
                  placeholder="Search models…"
                  aria-label="Search models"
                  value={modelSearch}
                  onChange={(e) => setModelSearch(e.target.value)}
                />
              </div>
            </div>

            {filteredModels.length > 0 ? (
              <div className="settings-models-list">
                {filteredModels.map((m) => {
                  const active = m.id === selectedModelId;
                  return (
                    <button
                      key={m.id}
                      type="button"
                      className={`glass-card glass-card--interactive settings-model-row ${
                        active ? 'glass-card--selected' : ''
                      }`}
                      disabled={m.chat_selectable === false}
                      onClick={() => {
                        setSelectedModelId(m.id);
                        setSettingsOpen(false);
                      }}
                    >
                      <div className="settings-model-row__main">
                        <Cpu size={14} aria-hidden="true" />
                        <span className="settings-model-row__name">
                          {m.name || m.id}
                        </span>
                      </div>
                      <div className="settings-model-row__meta mono">
                        {m.provider ? <span>{m.provider}</span> : null}
                        {m.context ? <span>{m.context}</span> : null}
                        {m.specialty ? (
                          <span className="settings-model-row__spec">
                            {m.specialty}
                          </span>
                        ) : null}
                      </div>
                    </button>
                  );
                })}
              </div>
            ) : (
              <p className="workbench-empty">
                No models returned by backend. Ensure Ollama is running or switch
                routing policy to Balanced / NVIDIA Only with an API key.
              </p>
            )}
          </section>
        </div>
      </GlassSurface>
    </div>
  );
}
