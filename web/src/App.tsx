import { RequireAuth } from './features/auth/RequireAuth';
import { AppShell } from './app/AppShell';

const App = (): JSX.Element => (
  <RequireAuth>
    <AppShell />
  </RequireAuth>
);

export default App;
