import { AlertTriangle, CheckCircle2, Info, X, XCircle } from 'lucide-react';
import { useStudioStore } from '../state/useStudioStore';
import type { ToastTone } from '../types/workspace';
import { GlassSurface } from './GlassSurface';

function ToastIcon({ tone }: { tone: ToastTone }) {
  switch (tone) {
    case 'success':
      return <CheckCircle2 size={16} aria-hidden="true" />;
    case 'warning':
      return <AlertTriangle size={16} aria-hidden="true" />;
    case 'danger':
      return <XCircle size={16} aria-hidden="true" />;
    default:
      return <Info size={16} aria-hidden="true" />;
  }
}

export function ToastRegion() {
  const { toasts, dismissToast } = useStudioStore();

  return (
    <div
      className="toast-region"
      role="status"
      aria-live="polite"
      aria-relevant="additions text"
    >
      {toasts.map((toast) => (
        <GlassSurface
          key={toast.id}
          tier={3}
          className={`toast-item toast-item--${toast.tone}`}
        >
          <span className="toast-item__icon">
            <ToastIcon tone={toast.tone} />
          </span>
          <div className="toast-item__body">
            <div className="toast-item__title">{toast.title}</div>
            {toast.description ? (
              <div className="toast-item__desc">{toast.description}</div>
            ) : null}
          </div>
          {toast.action ? (
            <button
              type="button"
              className="btn-ghost btn-sm toast-item__action"
              onClick={() => {
                toast.action?.onAction();
                dismissToast(toast.id);
              }}
            >
              {toast.action.label}
            </button>
          ) : null}
          <button
            type="button"
            className="toast-item__close"
            aria-label={`Dismiss notification: ${toast.title}`}
            onClick={() => dismissToast(toast.id)}
          >
            <X size={15} aria-hidden="true" />
          </button>
        </GlassSurface>
      ))}
    </div>
  );
}
