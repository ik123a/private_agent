import React, { useEffect, useRef, useState } from 'react';
import {
  Activity,
  BookOpen,
  Command,
  Cpu,
  Menu,
  Moon,
  Shield,
  Sun,
  Terminal,
  X,
} from 'lucide-react';
import { useStudioStore } from '../state/useStudioStore';
import type { ViewId } from '../types/workspace';
import { CommandPalette } from './CommandPalette';
import { GlassSurface } from './GlassSurface';
import { StatusPill } from './StatusPill';
import { ToastRegion } from './ToastRegion';

interface NavConfigItem {
  id: ViewId;
  label: string;
  hint: string;
  icon: React.ReactNode;
}

const NAV_ITEMS: NavConfigItem[] = [
  {
    id: 'workspace',
    label: 'Workspace',
    hint: 'Prompts & Tool Gates',
    icon: <Terminal size={18} aria-hidden="true" />,
  },
  {
    id: 'runs',
    label: 'Runs & Telemetry',
    hint: 'Traces & Latency',
    icon: <Activity size={18} aria-hidden="true" />,
  },
  {
    id: 'vault',
    label: 'Knowledge Vault',
    hint: 'Local Markdown',
    icon: <BookOpen size={18} aria-hidden="true" />,
  },
  {
    id: 'models',
    label: 'Models & Privacy',
    hint: 'VRAM & Controls',
    icon: <Cpu size={18} aria-hidden="true" />,
  },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const {
    state,
    activeView,
    activeModel,
    navigate,
    setCommandPaletteOpen,
    toggleTheme,
  } = useStudioStore();

  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const menuButtonRef = useRef<HTMLButtonElement | null>(null);
  const closeDrawerButtonRef = useRef<HTMLButtonElement | null>(null);
  const wasMobileOpenRef = useRef(false);

  const pendingApprovals = state.runs.filter(
    (run) => run.status === 'awaiting_approval',
  ).length;

  useEffect(() => {
    if (mobileNavOpen) {
      wasMobileOpenRef.current = true;
      const timer = window.setTimeout(() => {
        closeDrawerButtonRef.current?.focus();
      }, 15);
      const handleEsc = (event: KeyboardEvent) => {
        if (event.key === 'Escape') {
          setMobileNavOpen(false);
        }
      };
      window.addEventListener('keydown', handleEsc);
      return () => {
        window.clearTimeout(timer);
        window.removeEventListener('keydown', handleEsc);
      };
    }

    if (wasMobileOpenRef.current) {
      wasMobileOpenRef.current = false;
      menuButtonRef.current?.focus();
    }
    return undefined;
  }, [mobileNavOpen]);

  const handleNavClick = (view: ViewId) => {
    navigate(view);
    setMobileNavOpen(false);
  };

  const renderRailContent = (isDrawer: boolean) => (
    <div className="nav-rail__inner">
      <div className="nav-rail__brand">
        <div className="nav-rail__brand-mark" aria-hidden="true">
          <Shield size={18} />
        </div>
        <div className="nav-rail__brand-text">
          <span className="nav-rail__title">Private Agent Studio</span>
          <span className="nav-rail__subtitle">Local-First Command</span>
        </div>
        {isDrawer ? (
          <button
            ref={closeDrawerButtonRef}
            type="button"
            className="btn-ghost btn-icon nav-rail__close"
            aria-label="Close navigation"
            onClick={() => setMobileNavOpen(false)}
          >
            <X size={18} aria-hidden="true" />
          </button>
        ) : null}
      </div>

      <button
        type="button"
        className="btn-ghost nav-rail__palette-btn"
        onClick={() => {
          setMobileNavOpen(false);
          setCommandPaletteOpen(true);
        }}
      >
        <Command size={15} aria-hidden="true" />
        <span>Command Palette</span>
        <kbd className="nav-rail__kbd">Ctrl+K</kbd>
      </button>

      <nav className="nav-rail__nav" aria-label="Primary navigation">
        {NAV_ITEMS.map((item) => {
          const isActive = activeView === item.id;
          return (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${isActive ? 'nav-item--active' : ''}`}
              aria-current={isActive ? 'page' : undefined}
              onClick={() => handleNavClick(item.id)}
            >
              <span className="nav-item__icon">{item.icon}</span>
              <span className="nav-item__text">
                <span className="nav-item__label">{item.label}</span>
                <span className="nav-item__hint">{item.hint}</span>
              </span>
              {item.id === 'runs' && pendingApprovals > 0 ? (
                <span
                  className="nav-item__badge"
                  aria-label={`${pendingApprovals} awaiting approval`}
                >
                  {pendingApprovals}
                </span>
              ) : null}
            </button>
          );
        })}
      </nav>

      <div className="nav-rail__footer">
        <GlassSurface tier={2} className="nav-rail__status-card">
          <div className="nav-rail__status-row">
            <span className="nav-rail__status-label">Privacy Posture</span>
            <StatusPill
              status={state.privacy.airGappedMode ? 'air_gapped' : 'hybrid'}
            />
          </div>
          <div className="nav-rail__model-row">
            <span className="nav-rail__status-label">Active Model</span>
            <span className="nav-rail__model-name mono">
              {activeModel ? activeModel.name : 'No model loaded'}
            </span>
          </div>
        </GlassSurface>

        <button
          type="button"
          className="btn-ghost nav-rail__theme-btn"
          onClick={toggleTheme}
        >
          {state.privacy.theme === 'dark' ? (
            <>
              <Sun size={16} aria-hidden="true" />
              <span>Frosted Ice (Light)</span>
            </>
          ) : (
            <>
              <Moon size={16} aria-hidden="true" />
              <span>Obsidian Glass (Dark)</span>
            </>
          )}
        </button>
      </div>
    </div>
  );

  return (
    <div className="app-shell">
      {/* Desktop Persistent Tier-1 Glass Navigation Rail */}
      <GlassSurface
        tier={1}
        as="aside"
        className="app-rail"
        aria-label="Workspace navigation sidebar"
      >
        {renderRailContent(false)}
      </GlassSurface>

      {/* Mobile Top Glass Header (< 1024px) */}
      <GlassSurface tier={1} as="header" className="app-mobile-header">
        <button
          ref={menuButtonRef}
          type="button"
          className="btn-ghost btn-icon app-mobile-header__menu"
          aria-label="Open navigation"
          aria-expanded={mobileNavOpen}
          aria-controls="mobile-nav-drawer"
          onClick={() => setMobileNavOpen(true)}
        >
          <Menu size={20} aria-hidden="true" />
        </button>

        <div className="app-mobile-header__brand">
          <Shield size={16} aria-hidden="true" />
          <span>Private Agent Studio</span>
        </div>

        <button
          type="button"
          className="btn-ghost btn-icon app-mobile-header__cmd"
          aria-label="Open Command Palette"
          onClick={() => setCommandPaletteOpen(true)}
        >
          <Command size={18} aria-hidden="true" />
        </button>
      </GlassSurface>

      {/* Mobile Slide-Over Glass Navigation Drawer */}
      {mobileNavOpen ? (
        <div
          className="mobile-drawer-backdrop"
          role="presentation"
          onClick={(event) => {
            if (event.target === event.currentTarget) {
              setMobileNavOpen(false);
            }
          }}
        >
          <GlassSurface
            id="mobile-nav-drawer"
            tier={3}
            as="aside"
            role="dialog"
            aria-modal="true"
            aria-label="Navigation drawer"
            className="mobile-drawer"
          >
            {renderRailContent(true)}
          </GlassSurface>
        </div>
      ) : null}

      {/* Single Main Landmark */}
      <main className="app-main">
        <div className="view-stage" data-view={activeView} key={activeView}>
          {children}
        </div>
      </main>

      <CommandPalette />
      <ToastRegion />
    </div>
  );
}
