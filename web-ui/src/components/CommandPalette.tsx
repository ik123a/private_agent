import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  Folder,
  GitCompare,
  MessageSquarePlus,
  Moon,
  PlayCircle,
  Search,
  Settings,
  Sparkles,
  Sun,
  X,
} from 'lucide-react';
import { useHarnessStore } from '../state/useHarnessStore';
import { GlassSurface } from './GlassSurface';

interface PaletteItem {
  id: string;
  group: 'Actions' | 'Threads' | 'Runs' | 'Workbench';
  title: string;
  subtitle: string;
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
    if (haystack[i] === q[qi]) qi += 1;
  }
  return qi === q.length;
}

export function CommandPalette() {
  const {
    threads,
    runs,
    theme,
    commandPaletteOpen,
    setCommandPaletteOpen,
    createNewThread,
    selectThread,
    selectRun,
    setInspectorTab,
    setSettingsOpen,
    toggleTheme,
    exportRunTrace,
  } = useHarnessStore();

  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const restoreFocusRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const onGlobalKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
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
    window.addEventListener('keydown', onGlobalKey);
    return () => window.removeEventListener('keydown', onGlobalKey);
  }, [commandPaletteOpen, setCommandPaletteOpen]);

  useEffect(() => {
    if (commandPaletteOpen) {
      setQuery('');
      setSelectedIndex(0);
      const t = window.setTimeout(() => inputRef.current?.focus(), 10);
      const onEsc = (e: KeyboardEvent) => {
        if (e.key === 'Escape') {
          e.preventDefault();
          setCommandPaletteOpen(false);
        }
      };
      window.addEventListener('keydown', onEsc);
      return () => {
        window.clearTimeout(t);
        window.removeEventListener('keydown', onEsc);
      };
    }
    const prev = restoreFocusRef.current;
    restoreFocusRef.current = null;
    if (prev && document.contains(prev)) prev.focus();
    return undefined;
  }, [commandPaletteOpen, setCommandPaletteOpen]);

  const close = () => setCommandPaletteOpen(false);

  const items: PaletteItem[] = useMemo(() => {
    const base: PaletteItem[] = [
      {
        id: 'act-new-chat',
        group: 'Actions',
        title: 'New Agent Thread',
        subtitle: 'Start a new conversation or coding task',
        icon: <MessageSquarePlus size={15} aria-hidden="true" />,
        onSelect: () => {
          createNewThread('agent');
          close();
        },
      },
      {
        id: 'act-new-plan',
        group: 'Actions',
        title: 'New Plan Run',
        subtitle: 'Inspect workspace files & draft a plan',
        icon: <Sparkles size={15} aria-hidden="true" />,
        onSelect: () => {
          createNewThread('durable_plan');
          close();
        },
      },
      {
        id: 'act-settings',
        group: 'Actions',
        title: 'Models, Routing & API Settings',
        subtitle: 'Choose model, routing policy, API keys & glass theme',
        icon: <Settings size={15} aria-hidden="true" />,
        onSelect: () => {
          close();
          setSettingsOpen(true);
        },
      },
      {
        id: 'act-theme',
        group: 'Actions',
        title:
          theme === 'dark'
            ? 'Switch to Frosted Ice (Light)'
            : 'Switch to Obsidian Glass (Dark)',
        subtitle: 'Toggle glassmorphism palette',
        icon:
          theme === 'dark' ? (
            <Sun size={15} aria-hidden="true" />
          ) : (
            <Moon size={15} aria-hidden="true" />
          ),
        onSelect: () => {
          toggleTheme();
          close();
        },
      },
      {
        id: 'act-export',
        group: 'Actions',
        title: 'Export Active Trace JSON',
        subtitle: 'Download redacted trace bundle',
        icon: <Activity size={15} aria-hidden="true" />,
        onSelect: () => {
          exportRunTrace();
          close();
        },
      },
      {
        id: 'wb-diff',
        group: 'Workbench',
        title: 'Open Diff & Git Inspector',
        subtitle: 'Inspect repository changes and run evidence',
        icon: <GitCompare size={15} aria-hidden="true" />,
        onSelect: () => {
          setInspectorTab('diff');
          close();
        },
      },
      {
        id: 'wb-files',
        group: 'Workbench',
        title: 'Open Workspace Files Browser',
        subtitle: 'Preview and attach repository files',
        icon: <Folder size={15} aria-hidden="true" />,
        onSelect: () => {
          setInspectorTab('files');
          close();
        },
      },
      {
        id: 'wb-trace',
        group: 'Workbench',
        title: 'Open Run Trace Inspector',
        subtitle: 'Inspect live SSE tool calls & budgets',
        icon: <Activity size={15} aria-hidden="true" />,
        onSelect: () => {
          setInspectorTab('trace');
          close();
        },
      },
    ];

    const threadItems: PaletteItem[] = threads.slice(0, 8).map((t) => ({
      id: `th-${t.id}`,
      group: 'Threads',
      title: t.title,
      subtitle: `${t.messages.length} messages · ${t.mode}`,
      icon: <Sparkles size={15} aria-hidden="true" />,
      onSelect: () => {
        selectThread(t.id);
        close();
      },
    }));

    const runItems: PaletteItem[] = runs.slice(0, 8).map((r) => ({
      id: `run-${r.id}`,
      group: 'Runs',
      title: r.goal || r.id,
      subtitle: `${r.state}${r.model ? ` · ${r.model}` : r.mode ? ` · ${r.mode}` : ''}`,
      icon: <PlayCircle size={15} aria-hidden="true" />,
      onSelect: () => {
        selectRun(r.id);
        close();
      },
    }));

    return [...base, ...threadItems, ...runItems];
  }, [
    createNewThread,
    exportRunTrace,
    runs,
    selectRun,
    selectThread,
    setInspectorTab,
    setSettingsOpen,
    theme,
    threads,
    toggleTheme,
  ]);

  const filtered = useMemo(
    () =>
      items.filter((item) =>
        fuzzyMatch(query, `${item.group} ${item.title} ${item.subtitle}`),
      ),
    [items, query],
  );

  useEffect(() => {
    if (selectedIndex >= filtered.length) setSelectedIndex(0);
  }, [filtered.length, selectedIndex]);

  if (!commandPaletteOpen) return null;

  const onKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (e.key === 'Escape') {
      e.preventDefault();
      close();
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (filtered.length > 0) {
        setSelectedIndex((p) => (p + 1) % filtered.length);
      }
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (filtered.length > 0) {
        setSelectedIndex((p) => (p - 1 + filtered.length) % filtered.length);
      }
    } else if (e.key === 'Enter') {
      e.preventDefault();
      filtered[selectedIndex]?.onSelect();
    }
  };

  return (
    <div
      className="command-palette-backdrop"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <GlassSurface
        tier={3}
        role="dialog"
        aria-modal="true"
        aria-label="Command Palette"
        className="command-palette"
        onKeyDown={onKeyDown}
      >
        <div className="command-palette__header">
          <Search
            size={17}
            className="command-palette__search-icon"
            aria-hidden="true"
          />
          <input
            ref={inputRef}
            type="text"
            className="command-palette__input"
            placeholder="Jump to thread, run, workbench tab, or action…"
            aria-label="Search commands"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setSelectedIndex(0);
            }}
          />
          <button
            type="button"
            className="btn-ghost btn-sm btn-icon"
            aria-label="Close Command Palette"
            onClick={close}
          >
            <X size={15} aria-hidden="true" />
          </button>
        </div>

        <div className="command-palette__list" role="listbox">
          {filtered.length === 0 ? (
            <div className="command-palette__empty">
              No matches for &ldquo;{query}&rdquo;.
            </div>
          ) : (
            filtered.map((item, idx) => (
              <button
                key={item.id}
                type="button"
                role="option"
                aria-selected={idx === selectedIndex}
                className={`command-palette__item ${
                  idx === selectedIndex ? 'command-palette__item--active' : ''
                }`}
                onMouseEnter={() => setSelectedIndex(idx)}
                onClick={item.onSelect}
              >
                <span className="command-palette__item-icon">{item.icon}</span>
                <span className="command-palette__item-body">
                  <span className="command-palette__item-title">
                    {item.title}
                  </span>
                  <span className="command-palette__item-sub">
                    {item.subtitle}
                  </span>
                </span>
                <span className="command-palette__item-group mono">
                  {item.group}
                </span>
              </button>
            ))
          )}
        </div>
      </GlassSurface>
    </div>
  );
}
