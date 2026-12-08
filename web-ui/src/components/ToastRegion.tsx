import { CheckCircle2, Info, ShieldAlert, X, XCircle } from 'lucide-react';
import { useHarnessStore } from '../state/useHarnessStore';
import { GlassSurface } from './GlassSurface';

export function ToastRegion() {
  const { toasts, dismissToast } = useHarnessStore();

  if (toasts.length === 0) return null;

  return (
    <div
      className="toast-region"
      role="region"
      aria-label="Notifications"
      aria-live="polite"
    >
      {toasts.map((toast) => {
        const icon =
          toast.tone === 'success' ? (
            <CheckCircle2 size={16} aria-hidden="true" />
          ) : toast.tone === 'warning' ? (
            <ShieldAlert size={16} aria-hidden="true" />
          ) : toast.tone === 'danger' ? (
            <XCircle size={16} aria-hidden="true" />
          ) : (
            <Info size={16} aria-hidden="true" />
          );

        return (
          <GlassSurface
            key={toast.id}
            tier={3}
            className={`toast-item toast-item--${toast.tone}`}
            role="status"
          >
            <span className="toast-item__icon">{icon}</span>
            <div className="toast-item__body">
              <strong className="toast-item__title">{toast.title}</strong>
              {toast.description ? (
                <p className="toast-item__desc">{toast.description}</p>
              ) : null}
            </div>
            {toast.actionLabel && toast.onAction ? (
              <button
                type="button"
                className="btn-primary btn-sm toast-item__action"
                onClick={() => {
                  toast.onAction?.();
                  dismissToast(toast.id);
                }}
              >
                {toast.actionLabel}
              </button>
            ) : null}
            <button
              type="button"
              className="toast-item__close"
              aria-label="Dismiss notification"
              onClick={() => dismissToast(toast.id)}
            >
              <X size={14} aria-hidden="true" />
            </button>
          </GlassSurface>
        );
      })}
    </div>
  );
}
