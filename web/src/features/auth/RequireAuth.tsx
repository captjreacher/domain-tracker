import { PropsWithChildren } from 'react';
import { useAuthContext } from './useAuthContext';
import { AuthDialog } from './components/AuthDialog';
import { MissingSupabaseConfig } from './components/MissingSupabaseConfig';

export const RequireAuth = ({ children }: PropsWithChildren): JSX.Element => {
  const { session, loading, supabaseConfigured } = useAuthContext();

  if (!supabaseConfigured) {
    return <MissingSupabaseConfig />;
  }

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center bg-slate-100 dark:bg-slate-950">
        <p className="text-slate-600 dark:text-slate-300">Checking your session…</p>
      </div>
    );
  }

  if (!session) {
    return <AuthDialog />;
  }

  return <>{children}</>;
};
