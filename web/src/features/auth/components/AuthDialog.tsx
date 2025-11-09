import { useEffect, useState } from 'react';
import { ThemeSupa } from '@supabase/auth-ui-shared';
import { Auth } from '@supabase/auth-ui-react';
import { supabaseClient } from '../../../lib/supabaseClient';
import { env } from '../../../lib/env';

export const AuthDialog = (): JSX.Element => {
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!supabaseClient) {
    return null;
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-100 via-white to-slate-200 p-6 dark:from-slate-900 dark:via-slate-950 dark:to-slate-900">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-xl transition dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-6 text-center">
          <h1 className="text-2xl font-semibold text-slate-900 dark:text-white">Welcome to DotcomSeekr Web</h1>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Sign in with your Supabase credentials to access the domain tracker dashboard.
          </p>
        </div>
        {mounted && (
          <Auth
            supabaseClient={supabaseClient}
            providers={['google', 'github']}
            appearance={{
              theme: ThemeSupa,
              variables: {
                default: {
                  colors: {
                    brand: '#2563eb',
                    brandAccent: '#1d4ed8',
                  },
                },
              },
            }}
            theme="dark"
            redirectTo={env.apiBaseUrl}
          />
        )}
      </div>
    </div>
  );
};
