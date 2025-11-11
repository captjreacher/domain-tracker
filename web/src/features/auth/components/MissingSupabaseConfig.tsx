import { env } from '../../../lib/env';

export const MissingSupabaseConfig = (): JSX.Element => (
  <div className="flex min-h-screen items-center justify-center bg-slate-100 p-6 text-slate-800 dark:bg-slate-950 dark:text-slate-200">
    <div className="w-full max-w-xl space-y-4 rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center shadow-lg dark:border-slate-700 dark:bg-slate-900">
      <h1 className="text-2xl font-semibold">Supabase credentials required</h1>
      <p className="text-sm leading-6">
        The web dashboard needs <code className="rounded bg-slate-200 px-1 py-0.5 dark:bg-slate-800">VITE_SUPABASE_URL</code> and
        <code className="ml-1 rounded bg-slate-200 px-1 py-0.5 dark:bg-slate-800">VITE_SUPABASE_ANON_KEY</code> to enable
        authentication. Update your <code className="rounded bg-slate-200 px-1 py-0.5 dark:bg-slate-800">.env.local</code> (or
        environment variables) with valid values from your Supabase project and restart the dev server.
      </p>
      <p className="text-xs leading-5 text-slate-500 dark:text-slate-400">
        Placeholder values such as <span className="font-mono">https://your-project.supabase.co</span> are ignored to prevent
        misconfiguration—replace them with your real project URL and public anon key.
      </p>
      <p className="text-sm leading-6">
        Until these values are provided, sign-in is disabled and the dashboard cannot load. The current API base URL is
        <span className="ml-1 font-mono text-xs">{env.apiBaseUrl}</span>.
      </p>
    </div>
  </div>
);
