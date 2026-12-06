import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  BookOpen,
  Check,
  Edit3,
  Pin,
  Plus,
  Search,
  Trash2,
  X,
} from 'lucide-react';
import { EmptyState } from '../components/EmptyState';
import { GlassSurface } from '../components/GlassSurface';
import { useStudioStore } from '../state/useStudioStore';
import type { VaultEntry, VaultTag } from '../types/workspace';
import { MarkdownContent } from './WorkspaceView';

type TagFilter = 'All' | VaultTag;

const TAG_FILTERS: TagFilter[] = [
  'All',
  'Architecture',
  'Prompts',
  'Research',
  'Policies',
];

const VAULT_TAGS: VaultTag[] = [
  'Architecture',
  'Prompts',
  'Research',
  'Policies',
];

function formatDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString([], {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

export function VaultView() {
  const {
    state,
    selectedVaultEntryId,
    setSelectedVaultEntryId,
    createVaultEntry,
    updateVaultEntry,
    togglePinVaultEntry,
    deleteVaultEntry,
  } = useStudioStore();

  const [tagFilter, setTagFilter] = useState<TagFilter>('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedId, setSelectedId] = useState<string>(() => {
    if (
      selectedVaultEntryId &&
      state.vault.some((e) => e.id === selectedVaultEntryId)
    ) {
      return selectedVaultEntryId;
    }
    return state.vault[0]?.id ?? '';
  });
  const [mobileDetailOpen, setMobileDetailOpen] = useState<boolean>(() =>
    Boolean(
      selectedVaultEntryId &&
        state.vault.some((e) => e.id === selectedVaultEntryId),
    ),
  );

  // Inline editing state
  const [isEditing, setIsEditing] = useState(false);
  const [editTitle, setEditTitle] = useState('');
  const [editTag, setEditTag] = useState<VaultTag>('Architecture');
  const [editSummary, setEditSummary] = useState('');
  const [editContent, setEditContent] = useState('');

  // New Entry modal state
  const [newModalOpen, setNewModalOpen] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newTag, setNewTag] = useState<VaultTag>('Architecture');
  const [newSummary, setNewSummary] = useState('');
  const [newContent, setNewContent] = useState('');
  const [newPinned, setNewPinned] = useState(false);
  const [newError, setNewError] = useState<string | null>(null);

  const newEntryBtnRef = useRef<HTMLButtonElement | null>(null);
  const modalTitleInputRef = useRef<HTMLInputElement | null>(null);
  const wasModalOpenRef = useRef(false);
  const prevMobileDetailOpenRef = useRef(mobileDetailOpen);

  // Modal focus + Escape handling
  useEffect(() => {
    if (newModalOpen) {
      wasModalOpenRef.current = true;
      const timer = window.setTimeout(() => {
        modalTitleInputRef.current?.focus();
      }, 15);
      const handleKey = (event: KeyboardEvent) => {
        if (event.key === 'Escape') {
          event.preventDefault();
          setNewModalOpen(false);
        }
      };
      window.addEventListener('keydown', handleKey);
      return () => {
        window.clearTimeout(timer);
        window.removeEventListener('keydown', handleKey);
      };
    }

    if (wasModalOpenRef.current) {
      wasModalOpenRef.current = false;
      newEntryBtnRef.current?.focus();
    }
    return undefined;
  }, [newModalOpen]);

  const filteredEntries = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = state.vault.filter((entry) => {
      if (tagFilter !== 'All' && entry.tag !== tagFilter) {
        return false;
      }
      if (!q) return true;
      return (
        entry.title.toLowerCase().includes(q) ||
        entry.summary.toLowerCase().includes(q) ||
        entry.content.toLowerCase().includes(q) ||
        entry.tag.toLowerCase().includes(q)
      );
    });

    return [...list].sort((a, b) => {
      if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
      return b.updatedAt.localeCompare(a.updatedAt);
    });
  }, [searchQuery, state.vault, tagFilter]);

  const selectedEntry: VaultEntry | null = useMemo(() => {
    if (filteredEntries.length === 0) return null;
    return (
      filteredEntries.find((e) => e.id === selectedId) ?? filteredEntries[0]
    );
  }, [filteredEntries, selectedId]);

  // Sync with deep-link selectedVaultEntryId from CommandPalette / store
  useEffect(() => {
    if (!selectedVaultEntryId) return;
    const target = state.vault.find((e) => e.id === selectedVaultEntryId);
    if (!target) return;
    setTagFilter('All');
    setSearchQuery('');
    setSelectedId(target.id);
    setIsEditing(false);
    setMobileDetailOpen(true);
    if (typeof window !== 'undefined') {
      window.scrollTo({ top: 0, behavior: 'auto' });
    }
  }, [selectedVaultEntryId, state.vault]);

  // Ensure scroll resets to top after mobile list/detail pane swaps commit
  useEffect(() => {
    if (prevMobileDetailOpenRef.current !== mobileDetailOpen) {
      prevMobileDetailOpenRef.current = mobileDetailOpen;
      if (typeof window !== 'undefined') {
        window.scrollTo({ top: 0, behavior: 'auto' });
      }
    }
  }, [mobileDetailOpen]);

  // Keep selectedId synchronized when entries change
  useEffect(() => {
    if (
      selectedVaultEntryId &&
      selectedEntry?.id !== selectedVaultEntryId &&
      state.vault.some((e) => e.id === selectedVaultEntryId)
    ) {
      return;
    }
    if (selectedEntry && selectedEntry.id !== selectedId) {
      setSelectedId(selectedEntry.id);
      setIsEditing(false);
    }
  }, [selectedEntry, selectedId, selectedVaultEntryId, state.vault]);

  const clearFilters = () => {
    setTagFilter('All');
    setSearchQuery('');
  };

  const handleSelectEntry = (entry: VaultEntry) => {
    setSelectedVaultEntryId(null);
    setSelectedId(entry.id);
    setIsEditing(false);
    setMobileDetailOpen(true);
    if (typeof window !== 'undefined') {
      window.scrollTo({ top: 0, behavior: 'auto' });
    }
  };

  const startEditing = () => {
    if (!selectedEntry) return;
    setEditTitle(selectedEntry.title);
    setEditTag(selectedEntry.tag);
    setEditSummary(selectedEntry.summary);
    setEditContent(selectedEntry.content);
    setIsEditing(true);
  };

  const saveEdit = (event: React.FormEvent) => {
    event.preventDefault();
    if (!selectedEntry) return;
    updateVaultEntry(selectedEntry.id, {
      title: editTitle.trim() || selectedEntry.title,
      tag: editTag,
      summary: editSummary.trim() || selectedEntry.summary,
      content: editContent,
    });
    setIsEditing(false);
  };

  const handleDeleteSelected = () => {
    if (!selectedEntry) return;
    const idToDelete = selectedEntry.id;
    const remaining = filteredEntries.filter((e) => e.id !== idToDelete);
    setIsEditing(false);
    setMobileDetailOpen(false);
    setSelectedVaultEntryId(null);
    deleteVaultEntry(idToDelete);
    setSelectedId(remaining[0]?.id ?? '');
  };

  const openNewModal = () => {
    setNewTitle('');
    setNewTag('Architecture');
    setNewSummary('');
    setNewContent('');
    setNewPinned(false);
    setNewError(null);
    setNewModalOpen(true);
  };

  const handleCreateEntry = (event: React.FormEvent) => {
    event.preventDefault();
    if (!newTitle.trim() || !newContent.trim()) {
      setNewError('Provide both a title and Markdown content before saving.');
      return;
    }

    const created = createVaultEntry({
      title: newTitle.trim(),
      tag: newTag,
      summary: newSummary.trim() || 'Local Markdown knowledge entry.',
      content: newContent,
      pinned: newPinned,
    });

    setTagFilter('All');
    setSearchQuery('');
    setSelectedVaultEntryId(null);
    setSelectedId(created.id);
    setIsEditing(false);
    setMobileDetailOpen(true);
    setNewModalOpen(false);
  };

  return (
    <section className="view-layout vault-view" aria-label="Knowledge Vault">
      {/* Header */}
      <header className="view-header">
        <div className="view-header__title-group">
          <h1>Knowledge Vault</h1>
          <p className="view-header__subtitle">
            Local-first Markdown memory, architectural specs &amp; policy notes (
            <span className="mono">{state.vault.length}</span> entries)
          </p>
        </div>
        <div className="view-header__actions">
          <button
            ref={newEntryBtnRef}
            type="button"
            className="btn-primary"
            onClick={openNewModal}
          >
            <Plus size={16} aria-hidden="true" />
            <span>New Entry</span>
          </button>
        </div>
      </header>

      {/* Filter Toolbar */}
      <GlassSurface tier={1} className="vault-toolbar">
        <div
          className="vault-toolbar__tags"
          role="group"
          aria-label="Filter Vault by tag"
        >
          {TAG_FILTERS.map((tag) => {
            const active = tagFilter === tag;
            return (
              <button
                key={tag}
                type="button"
                className={`filter-chip ${active ? 'filter-chip--active' : ''}`}
                aria-pressed={active}
                onClick={() => {
                  setSelectedVaultEntryId(null);
                  setTagFilter(tag);
                }}
              >
                {tag}
              </button>
            );
          })}
        </div>

        <div className="vault-toolbar__search">
          <Search
            size={15}
            className="vault-toolbar__search-icon"
            aria-hidden="true"
          />
          <input
            type="search"
            className="glass-input vault-toolbar__search-input"
            placeholder="Search Knowledge Vault…"
            aria-label="Search Knowledge Vault"
            value={searchQuery}
            onChange={(e) => {
              setSelectedVaultEntryId(null);
              setSearchQuery(e.target.value);
            }}
          />
        </div>
      </GlassSurface>

      {/* Master-Detail Split or Empty State */}
      {filteredEntries.length === 0 ? (
        <EmptyState
          icon={<BookOpen size={22} />}
          title="No matching Vault entries"
          description="No local Markdown notes matched your current tag or search filter."
          actionLabel="Clear filters"
          onAction={clearFilters}
        />
      ) : (
        <div
          className={`vault-layout ${
            mobileDetailOpen ? 'vault-layout--detail-open' : ''
          }`}
        >
          {/* List Pane */}
          <div
            className="vault-list-pane"
            role="list"
            aria-label="Vault entries"
          >
            {filteredEntries.map((entry) => {
              const isSelected = selectedEntry?.id === entry.id;
              return (
                <button
                  key={entry.id}
                  type="button"
                  role="listitem"
                  className={`glass-card glass-card--interactive vault-list-item ${
                    isSelected ? 'glass-card--selected' : ''
                  }`}
                  aria-current={isSelected ? 'true' : undefined}
                  onClick={() => handleSelectEntry(entry)}
                >
                  <div className="vault-list-item__top">
                    <span className="vault-tag-badge">{entry.tag}</span>
                    {entry.pinned ? (
                      <Pin
                        size={13}
                        className="vault-list-item__pin"
                        aria-label="Pinned"
                      />
                    ) : null}
                  </div>
                  <h2 className="vault-list-item__title">{entry.title}</h2>
                  <p className="vault-list-item__summary">{entry.summary}</p>
                  <span className="vault-list-item__date mono">
                    Updated {formatDate(entry.updatedAt)}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Reader / Editor Detail Pane */}
          {selectedEntry ? (
            <GlassSurface
              tier={2}
              as="article"
              className="vault-detail-pane"
              aria-label={selectedEntry.title}
            >
              <div className="vault-detail__topbar">
                <button
                  type="button"
                  className="btn-ghost btn-sm vault-back-btn"
                  onClick={() => {
                    setIsEditing(false);
                    setMobileDetailOpen(false);
                    setSelectedVaultEntryId(null);
                    if (typeof window !== 'undefined') {
                      window.scrollTo({ top: 0, behavior: 'auto' });
                    }
                  }}
                >
                  <ArrowLeft size={15} aria-hidden="true" />
                  <span>Back to Vault</span>
                </button>

                <div className="vault-detail__actions">
                  <button
                    type="button"
                    className={`btn-ghost btn-sm ${
                      selectedEntry.pinned ? 'vault-pin-active' : ''
                    }`}
                    aria-pressed={selectedEntry.pinned}
                    onClick={() => togglePinVaultEntry(selectedEntry.id)}
                  >
                    <Pin size={14} aria-hidden="true" />
                    <span>{selectedEntry.pinned ? 'Unpin' : 'Pin'}</span>
                  </button>

                  {!isEditing ? (
                    <button
                      type="button"
                      className="btn-ghost btn-sm"
                      onClick={startEditing}
                    >
                      <Edit3 size={14} aria-hidden="true" />
                      <span>Edit</span>
                    </button>
                  ) : null}

                  <button
                    type="button"
                    className="btn-danger btn-sm"
                    onClick={handleDeleteSelected}
                  >
                    <Trash2 size={14} aria-hidden="true" />
                    <span>Delete</span>
                  </button>
                </div>
              </div>

              {isEditing ? (
                <form className="vault-editor" onSubmit={saveEdit}>
                  <div className="vault-editor__row">
                    <label className="vault-field">
                      <span className="vault-field__label">Title</span>
                      <input
                        type="text"
                        className="glass-input"
                        value={editTitle}
                        onChange={(e) => setEditTitle(e.target.value)}
                      />
                    </label>

                    <label className="vault-field vault-field--tag">
                      <span className="vault-field__label">Tag</span>
                      <select
                        className="glass-select"
                        value={editTag}
                        onChange={(e) => setEditTag(e.target.value as VaultTag)}
                      >
                        {VAULT_TAGS.map((t) => (
                          <option key={t} value={t}>
                            {t}
                          </option>
                        ))}
                      </select>
                    </label>
                  </div>

                  <label className="vault-field">
                    <span className="vault-field__label">Summary</span>
                    <input
                      type="text"
                      className="glass-input"
                      value={editSummary}
                      onChange={(e) => setEditSummary(e.target.value)}
                    />
                  </label>

                  <label className="vault-field">
                    <span className="vault-field__label">Markdown Content</span>
                    <textarea
                      className="glass-textarea vault-editor__textarea mono"
                      rows={12}
                      value={editContent}
                      onChange={(e) => setEditContent(e.target.value)}
                    />
                  </label>

                  <div className="vault-editor__footer">
                    <button
                      type="button"
                      className="btn-ghost"
                      onClick={() => setIsEditing(false)}
                    >
                      Cancel
                    </button>
                    <button type="submit" className="btn-primary">
                      <Check size={15} aria-hidden="true" />
                      <span>Save Changes</span>
                    </button>
                  </div>
                </form>
              ) : (
                <div className="vault-reader">
                  <div className="vault-reader__meta">
                    <span className="vault-tag-badge">{selectedEntry.tag}</span>
                    {selectedEntry.pinned ? (
                      <span className="status-pill status-pill--info">Pinned</span>
                    ) : null}
                    <span className="vault-reader__date mono">
                      {formatDate(selectedEntry.updatedAt)}
                    </span>
                  </div>
                  <h2 className="vault-reader__title">{selectedEntry.title}</h2>
                  <p className="vault-reader__summary prose-measure">
                    {selectedEntry.summary}
                  </p>
                  <div className="vault-reader__divider" />
                  <div className="vault-reader__content prose-measure">
                    <MarkdownContent content={selectedEntry.content} />
                  </div>
                </div>
              )}
            </GlassSurface>
          ) : null}
        </div>
      )}

      {/* + New Entry Tier-3 Glass Modal */}
      {newModalOpen ? (
        <div
          className="vault-modal-backdrop"
          role="presentation"
          onClick={(e) => {
            if (e.target === e.currentTarget) {
              setNewModalOpen(false);
            }
          }}
        >
          <GlassSurface
            tier={3}
            role="dialog"
            aria-modal="true"
            aria-label="Create New Vault Entry"
            className="vault-modal"
          >
            <div className="vault-modal__header">
              <h2>New Knowledge Vault Entry</h2>
              <button
                type="button"
                className="btn-ghost btn-icon"
                aria-label="Close modal"
                onClick={() => setNewModalOpen(false)}
              >
                <X size={18} aria-hidden="true" />
              </button>
            </div>

            <form className="vault-modal__form" onSubmit={handleCreateEntry}>
              <div className="vault-editor__row">
                <label className="vault-field">
                  <span className="vault-field__label">Title</span>
                  <input
                    ref={modalTitleInputRef}
                    type="text"
                    className="glass-input"
                    placeholder="e.g. Local RAG Policy"
                    value={newTitle}
                    onChange={(e) => {
                      setNewTitle(e.target.value);
                      if (newError) setNewError(null);
                    }}
                  />
                </label>

                <label className="vault-field vault-field--tag">
                  <span className="vault-field__label">Tag</span>
                  <select
                    className="glass-select"
                    value={newTag}
                    onChange={(e) => setNewTag(e.target.value as VaultTag)}
                  >
                    {VAULT_TAGS.map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <label className="vault-field">
                <span className="vault-field__label">Summary</span>
                <input
                  type="text"
                  className="glass-input"
                  placeholder="Short one-line description…"
                  value={newSummary}
                  onChange={(e) => setNewSummary(e.target.value)}
                />
              </label>

              <label className="vault-field">
                <span className="vault-field__label">Markdown Content</span>
                <textarea
                  className="glass-textarea vault-editor__textarea mono"
                  rows={8}
                  placeholder={'# Heading\n\nWrite Markdown notes here…'}
                  value={newContent}
                  onChange={(e) => {
                    setNewContent(e.target.value);
                    if (newError) setNewError(null);
                  }}
                />
              </label>

              <label className="vault-modal__checkbox">
                <input
                  type="checkbox"
                  checked={newPinned}
                  onChange={(e) => setNewPinned(e.target.checked)}
                />
                <span>Pin entry to top of Knowledge Vault</span>
              </label>

              {newError ? (
                <p className="vault-modal__error" role="alert">
                  {newError}
                </p>
              ) : null}

              <div className="vault-modal__footer">
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => setNewModalOpen(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  <Check size={15} aria-hidden="true" />
                  <span>Save Entry</span>
                </button>
              </div>
            </form>
          </GlassSurface>
        </div>
      ) : null}
    </section>
  );
}
