import React from 'react';
import {
  Activity,
  CheckCircle2,
  CircleDashed,
  Cpu,
  Globe,
  PauseCircle,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from 'lucide-react';
import type { ModelStatus, RunStatus, ToolStepStatus } from '../types/workspace';

export type StatusKind =
  | RunStatus
  | ToolStepStatus
  | ModelStatus
  | 'air_gapped'
  | 'hybrid';

interface StatusMeta {
  label: string;
  tone: 'info' | 'warning' | 'success' | 'danger' | 'neutral';
  icon: React.ReactNode;
}

const STATUS_MAP: Record<StatusKind, StatusMeta> = {
  running: {
    label: 'Running',
    tone: 'info',
    icon: <Activity size={13} aria-hidden="true" />,
  },
  awaiting_approval: {
    label: 'Awaiting Approval',
    tone: 'warning',
    icon: <ShieldAlert size={13} aria-hidden="true" />,
  },
  completed: {
    label: 'Completed',
    tone: 'success',
    icon: <CheckCircle2 size={13} aria-hidden="true" />,
  },
  failed: {
    label: 'Failed',
    tone: 'danger',
    icon: <XCircle size={13} aria-hidden="true" />,
  },
  paused: {
    label: 'Paused',
    tone: 'neutral',
    icon: <PauseCircle size={13} aria-hidden="true" />,
  },
  pending: {
    label: 'Pending',
    tone: 'neutral',
    icon: <CircleDashed size={13} aria-hidden="true" />,
  },
  denied: {
    label: 'Denied',
    tone: 'danger',
    icon: <XCircle size={13} aria-hidden="true" />,
  },
  loaded: {
    label: 'Loaded',
    tone: 'success',
    icon: <Cpu size={13} aria-hidden="true" />,
  },
  standby: {
    label: 'Standby',
    tone: 'warning',
    icon: <PauseCircle size={13} aria-hidden="true" />,
  },
  available: {
    label: 'Available',
    tone: 'neutral',
    icon: <CircleDashed size={13} aria-hidden="true" />,
  },
  air_gapped: {
    label: 'Air-Gapped',
    tone: 'success',
    icon: <ShieldCheck size={13} aria-hidden="true" />,
  },
  hybrid: {
    label: 'Hybrid Grounding',
    tone: 'info',
    icon: <Globe size={13} aria-hidden="true" />,
  },
};

export interface StatusPillProps {
  status: StatusKind;
  labelOverride?: string;
  className?: string;
}

export function StatusPill({
  status,
  labelOverride,
  className = '',
}: StatusPillProps) {
  const meta = STATUS_MAP[status];
  return (
    <span
      className={`status-pill status-pill--${meta.tone} ${className}`.trim()}
      data-status={status}
    >
      <span className="status-pill__icon">{meta.icon}</span>
      <span className="status-pill__label">{labelOverride ?? meta.label}</span>
    </span>
  );
}
