import React from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  PauseCircle,
  ShieldCheck,
  Wifi,
  WifiOff,
  XCircle,
} from 'lucide-react';

export type PillTone = 'info' | 'success' | 'warning' | 'danger' | 'neutral';

interface StatusMeta {
  label: string;
  tone: PillTone;
  icon: React.ReactNode;
}

export function StatusPill({
  status,
  labelOverride,
}: {
  status: string;
  labelOverride?: string;
}) {
  const key = status.toLowerCase();
  let meta: StatusMeta;

  switch (key) {
    case 'connected':
    case 'local_only':
      meta = {
        label: key === 'local_only' ? 'Local Only' : 'Connected',
        tone: 'success',
        icon:
          key === 'local_only' ? (
            <ShieldCheck size={12} aria-hidden="true" />
          ) : (
            <Wifi size={12} aria-hidden="true" />
          ),
      };
      break;
    case 'offline':
    case 'unavailable':
      meta = {
        label: 'Backend Offline',
        tone: 'warning',
        icon: <WifiOff size={12} aria-hidden="true" />,
      };
      break;
    case 'checking':
    case 'connecting':
    case 'reconnecting':
      meta = {
        label: key === 'reconnecting' ? 'Reconnecting' : 'Connecting',
        tone: 'info',
        icon: <Loader2 size={12} className="spin-icon" aria-hidden="true" />,
      };
      break;
    case 'running':
    case 'queued':
    case 'planning':
    case 'verifying':
    case 'recovering':
      meta = {
        label: key.charAt(0).toUpperCase() + key.slice(1),
        tone: 'info',
        icon: <Loader2 size={12} className="spin-icon" aria-hidden="true" />,
      };
      break;
    case 'waiting_for_approval':
    case 'awaiting_approval':
    case 'waiting_for_external_resource':
      meta = {
        label:
          key === 'waiting_for_external_resource'
            ? 'Waiting Provider'
            : 'Awaiting Approval',
        tone: 'warning',
        icon: <Clock size={12} aria-hidden="true" />,
      };
      break;
    case 'completed':
    case 'verified':
    case 'approved':
      meta = {
        label: key.charAt(0).toUpperCase() + key.slice(1),
        tone: 'success',
        icon: <CheckCircle2 size={12} aria-hidden="true" />,
      };
      break;
    case 'failed':
    case 'denied':
    case 'rejected':
    case 'blocked':
      meta = {
        label: key.charAt(0).toUpperCase() + key.slice(1),
        tone: 'danger',
        icon: <XCircle size={12} aria-hidden="true" />,
      };
      break;
    case 'paused':
    case 'cancelled':
      meta = {
        label: key === 'cancelled' ? 'Interrupted' : 'Paused',
        tone: 'neutral',
        icon: <PauseCircle size={12} aria-hidden="true" />,
      };
      break;
    case 'balanced':
    case 'nvidia_only':
    case 'selected_model':
    case 'custom_chain':
      meta = {
        label: key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
        tone: 'info',
        icon: <AlertTriangle size={12} aria-hidden="true" />,
      };
      break;
    default:
      meta = {
        label: status.replace(/_/g, ' '),
        tone: 'neutral',
        icon: null,
      };
      break;
  }

  return (
    <span className={`status-pill status-pill--${meta.tone}`}>
      {meta.icon ? <span className="status-pill__icon">{meta.icon}</span> : null}
      <span>{labelOverride ?? meta.label}</span>
    </span>
  );
}
