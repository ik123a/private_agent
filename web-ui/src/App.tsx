import React, { useState } from 'react';
import { CommandPalette } from './components/CommandPalette';
import { HarnessStage } from './components/HarnessStage';
import { SettingsModal } from './components/SettingsModal';
import { ThreadSidebar } from './components/ThreadSidebar';
import { ToastRegion } from './components/ToastRegion';
import { WorkbenchDrawer } from './components/WorkbenchDrawer';
import { useHarnessStore } from './state/useHarnessStore';

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

class HarnessErrorBoundary extends React.Component<
  { children: React.ReactNode },
  ErrorBoundaryState
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, message: error?.message || 'Unexpected render error.' };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="modal-backdrop" role="alert">
          <div className="glass-surface glass-3 settings-modal" style={{ padding: '24px', gap: '12px' }}>
            <h2>Interface recovery</h2>
            <p className="workbench-empty">{this.state.message}</p>
            <div className="settings-form__actions">
              <button
                type="button"
                className="btn-primary btn-sm"
                onClick={() => {
                  try {
                    localStorage.removeItem('private-agent-codex:v2');
                  } catch {
                    // ignore
                  }
                  window.location.reload();
                }}
              >
                Reset &amp; Reload
              </button>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

export default function App() {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const { inspectorOpen } = useHarnessStore();

  return (
    <HarnessErrorBoundary>
      <div
        className={`codex-shell ${
          inspectorOpen ? 'codex-shell--with-workbench' : ''
        }`}
      >
        <ThreadSidebar
          mobileOpen={mobileNavOpen}
          onCloseMobile={() => setMobileNavOpen(false)}
        />
        <HarnessStage onOpenMobileNav={() => setMobileNavOpen(true)} />
        <WorkbenchDrawer />
        <SettingsModal />
        <CommandPalette />
        <ToastRegion />
      </div>
    </HarnessErrorBoundary>
  );
}
