import { AppShell } from './components/AppShell';
import { useStudioStore } from './state/useStudioStore';
import { ModelsView } from './views/ModelsView';
import { RunsView } from './views/RunsView';
import { VaultView } from './views/VaultView';
import { WorkspaceView } from './views/WorkspaceView';

export default function App() {
  const { activeView } = useStudioStore();

  const renderView = () => {
    switch (activeView) {
      case 'runs':
        return <RunsView />;
      case 'vault':
        return <VaultView />;
      case 'models':
        return <ModelsView />;
      case 'workspace':
      default:
        return <WorkspaceView />;
    }
  };

  return <AppShell>{renderView()}</AppShell>;
}
