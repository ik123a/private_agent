import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  BookOpen,
  Cpu,
  Download,
  MessageSquarePlus,
  Moon,
  Search,
  ShieldCheck,
  Sparkles,
  Sun,
  Terminal,
  X,
} from 'lucide-react';
import { useStudioStore } from '../state/useStudioStore';
import { GlassSurface } from './GlassSurface';

interface PaletteEntry {
  id: string;
  group: 'Views' | 'Actions' | 'Sessions' | 'Vault';
  title: string;
  subtitle: string;
  keywords: string;
  icon: React.ReactNode;
  onSelect: () => void;
}

function fuzzyMatch(query: string, text: string): boolean {
  if (!query) return true;
  const q = query.toLowerCase().trim();
  const haystack = text.toLowerCase();
  if (haystack.includes(q)) return true;

  let qi = 0;
  for (let i = 0; i < haystack.length && qi < q.length; i += 1) {
    if (haystack[i] === q[qi]) {
      qi += 1;
    }
  }
  return qi === q.length;
}

export function CommandPalette() {
  const {
    state,
    commandPaletteOpen,
    setCommandPaletteOpen,
    navigate,
    openVaultEntry,
    createSession,
    selectSession,
    toggleTheme,
    updatePrivacy,
    exportLatestTrace,
  } = useStudioStore();

  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const restoreFocusRef = useRef<HTMLElement | null>(null);

  // Global Ctrl+K / Cmd+K shortcut
  useEffect(() => {
    const handleGlobalKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        if (!commandPaletteOpen) {
          restoreFocusRef.current =
            document.activeElement instanceof HTMLElement
              ? document.activeElement
              : null;
          setCommandPaletteOpen(true);
        } else {
          setCommandPaletteOpen(false);
        }
      }
    };
    window.addEventListener('keydown', handleGlobalKey);
    return () => window.removeEventListener('keydown', handleGlobalKey);
  }, [commandPaletteOpen, setCommandPaletteOpen]);

  // Focus input on open and restore focus on close
  useEffect(() => {
    if (commandPaletteOpen) {
      if (!restoreFocusRef.current && document.activeElement instanceof HTMLElement) {
        restoreFocusRef.current = document.activeElement;
      }
      setQuery('');
      setSelectedIndex(0);
      const timer = window.setTimeout(() => {
        inputRef.current?.focus();
      }, 10);
      return () => window.clearTimeout(timer);
    }

    const previous = restoreFocusRef.current;
    restoreFocusRef.current = null;
    if (previous && document.contains(previous)) {
      previous.focus();
    }
    return undefined;
  }, [commandPaletteOpen]);

  const closePalette = () => {
    setCommandPaletteOpen(false);
  };

  const entries: PaletteEntry[] = useMemo(() => {
    const baseEntries: PaletteEntry[] = [
      {
        id: 'view-workspace',
        group: 'Views',
        title: 'Go to Workspace',
        subtitle: 'Conversations, tool approvals & floating prompt composer',
        keywords: 'workspace chat prompt sessions',
        icon: <Terminal size={16} aria-hidden="true" />,
        onSelect: () => {
          navigate('workspace');
          closePalette();
        },
      },
      {
        id: 'view-runs',
        group: 'Views',
        title: 'Go to Runs & Telemetry',
        subtitle: 'Execution ledger, latency metrics & trace inspector',
        keywords: 'runs telemetry traces logs inspector',
        icon: <Activity size={16} aria-hidden="true" />,
        onSelect: () => {
          navigate('runs');
          closePalette();
        },
      },
      {
        id: 'view-vault',
        group: 'Views',
        title: 'Go to Knowledge Vault',
        subtitle: 'Local Markdown memory & policy notes',
        keywords: 'vault knowledge markdown docs memory',
        icon: <BookOpen size={16} aria-hidden="true" />,
        onSelect: () => {
          navigate('vault');
          closePalette();
        },
      },
      {
        id: 'view-models',
        group: 'Views',
        title: 'Go to Models & Privacy',
        subtitle: 'VRAM registry, Air-Gapped Mode, PII Redaction & theme',
        keywords: 'models privacy vram theme glass airgap',
        icon: <Cpu size={16} aria-hidden="true" />,
        onSelect: () => {
          navigate('models');
          closePalette();
        },
      },
      {
        id: 'act-new-session',
        group: 'Actions',
        title: 'New Session',
        subtitle: 'Start a fresh local conversation in Workspace',
        keywords: 'new session chat create',
        icon: <MessageSquarePlus size={16} aria-hidden="true" />,
        onSelect: () => {
          createSession();
          closePalette();
        },
      },
      {
        id: 'act-switch-theme',
        group: 'Actions',
        title:
          state.privacy.theme === 'dark'
            ? 'Switch Theme to Frosted Ice (Light)'
            : 'Switch Theme to Obsidian Glass (Dark)',
        subtitle: 'Toggle workspace glassmorphism theme mode',
        keywords: 'switch theme dark light obsidian frosted',
        icon:
          state.privacy.theme === 'dark' ? (
            <Sun size={16} aria-hidden="true" />
          ) : (
            <Moon size={16} aria-hidden="true" />
          ),
        onSelect: () => {
          toggleTheme();
          closePalette();
        },
      },
      {
        id: 'act-airgap',
        group: 'Actions',
        title: state.privacy.airGappedMode
          ? 'Disable Air-Gapped Mode'
          : 'Enable Air-Gapped Mode',
        subtitle: 'Lock or unlock Web Grounding across Workspace prompts',
        keywords: 'air-gapped airgap privacy network toggle',
        icon: <ShieldCheck size={16} aria-hidden="true" />,
        onSelect: () => {
          updatePrivacy({ airGappedMode: !state.privacy.airGappedMode });
          closePalette();
        },
      },
      {
        id: 'act-export-trace',
        group: 'Actions',
        title: 'Export Latest Trace JSON',
        subtitle: 'Download latest run trace respecting PII Redaction',
        keywords: 'export trace json download telemetry',
        icon: <Download size={16} aria-hidden="true" />,
        onSelect: () => {
          exportLatestTrace();
          closePalette();
        },
      },
    ];

    const sessionEntries: PaletteEntry[] = state.sessions.map((session) => ({
      id: `sess-${session.id}`,
      group: 'Sessions',
      title: session.title,
      subtitle: `${session.messages.length} messages · Model: ${session.modelId || 'Unassigned'}`,
      keywords: `session ${session.title} ${session.modelId}`,
      icon: <Sparkles size={16} aria-hidden="true" />,
      onSelect: () => {
        selectSession(session.id);
        navigate('workspace');
        closePalette();
      },
    }));

    const vaultEntries: PaletteEntry[] = state.vault.map((entry) => ({
      id: `vault-${entry.id}`,
      group: 'Vault',
      title: entry.title,
      subtitle: `${entry.tag} · ${entry.summary}`,
      keywords: `vault ${entry.tag} ${entry.title} ${entry.summary}`,
      icon: <BookOpen size={16} aria-hidden="true" />,
      onSelect: () => {
        openVaultEntry(entry.id);
        closePalette();
      },
    }));

    return [...baseEntries, ...sessionEntries, ...vaultEntries];
  }, [
    createSession,
    exportLatestTrace,
    navigate,
    openVaultEntry,
    selectSession,
    state.privacy.airGappedMode,
    state.privacy.theme,
    state.sessions,
    state.vault,
    toggleTheme,
    updatePrivacy,
  ]);

  const filteredEntries = useMemo(() => {
    return entries.filter((entry) =>
      fuzzyMatch(
        query,
        `${entry.group} ${entry.title} ${entry.subtitle} ${entry.keywords}`,
      ),
    );
  }, [entries, query]);

  useEffect(() => {
    if (selectedIndex >= filteredEntries.length) {
      setSelectedIndex(0);
    }
  }, [filteredEntries.length, selectedIndex]);

  if (!commandPaletteOpen) {
    return null;
  }

  const handleKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'Escape') {
      event.preventDefault();
      closePalette();
      return;
    }
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      if (filteredEntries.length > 0) {
        setSelectedIndex((prev) => (prev + 1) % filteredEntries.length);
      }
      return;
    }
    if (event.key === 'ArrowUp') {
      event.preventDefault();
      if (filteredEntries.length > 0) {
        setSelectedIndex(
          (prev) => (prev - 1 + filteredEntries.length) % filteredEntries.length,
        );
      }
      return;
    }
    if (event.key === 'Enter') {
      event.preventDefault();
      const chosen = filteredEntries[selectedIndex];
      if (chosen) {
        chosen.onSelect();
      }
    }
  };

  return (
    <div
      className="command-palette-backdrop"
      role="presentation"
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          closePalette();
        }
      }}
    >
      <GlassSurface
        tier={3}
        className="command-palette"
        role="dialog"
        aria-modal="true"
        aria-label="Command Palette"
        onKeyDown={handleKeyDown}
      >
        <div className="command-palette__header">
          <Search
            size={18}
            className="command-palette__search-icon"
            aria-hidden="true"
          />
          <input
            ref={inputRef}
            type="text"
            className="command-palette__input"
            placeholder="Jump to view, session, vault note, or action…"
            aria-label="Search commands, views, sessions, and vault documents"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setSelectedIndex(0);
            }}
          />
          <button
            type="button"
            className="btn-ghost btn-sm btn-icon"
            aria-label="Close Command Palette"
            onClick={closePalette}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <div className="command-palette__list" role="listbox">
          {filteredEntries.length === 0 ? (
            <div className="command-palette__empty">
              No matching views, sessions, or commands for &ldquo;{query}&rdquo;.
            </div>
          ) : (
            filteredEntries.map((item, index) => {
              const isSelected = index === selectedIndex;
              return (
                <button
                  key={item.id}
                  type="button"
                  role="option"
                  aria-selected={isSelected}
                  className={`command-palette__item ${
                    isSelected ? 'command-palette__item--active' : ''
                  }`}
                  onMouseEnter={() => setSelectedIndex(index)}
                  onClick={item.onSelect}
                >
                  <span className="command-palette__item-icon">{item.icon}</span>
                  <span className="command-palette__item-text">
                    <span className="command-palette__item-title">
                      {item.title}
                    </span>
                    <span className="command-palette__item-sub">
                      {item.subtitle}
                    </span>
                  </span>
                  <span className="command-palette__item-group">{item.group}</span>
                </button>
              );
            })
          )}
        </div>

        <div className="command-palette__footer">
          <span>
            <kbd>↑</kbd> <kbd>↓</kbd> Navigate
          </span>
          <span>
            <kbd>Enter</kbd> Execute
          </span>
          <span>
            <kbd>Esc</kbd> Close
          </span>
        </div>
      </GlassSurface>
    </div>
  );
}
