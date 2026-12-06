import React from 'react';
import { GlassSurface } from './GlassSurface';

export interface EmptyStateProps {
  icon: React.ReactNode;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  className?: string;
}

export function EmptyState({
  icon,
  title,
  description,
  actionLabel,
  onAction,
  className = '',
}: EmptyStateProps) {
  return (
    <GlassSurface
      tier={2}
      className={`empty-state ${className}`.trim()}
      role="region"
      aria-label={title}
    >
      <div className="empty-state__icon" aria-hidden="true">
        {icon}
      </div>
      <h2 className="empty-state__title">{title}</h2>
      <p className="empty-state__description">{description}</p>
      {actionLabel && onAction ? (
        <button
          type="button"
          className="btn-primary empty-state__action"
          onClick={onAction}
        >
          {actionLabel}
        </button>
      ) : null}
    </GlassSurface>
  );
}
