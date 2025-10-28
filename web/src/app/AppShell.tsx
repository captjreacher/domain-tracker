import { useEffect } from 'react';
import { FiLogOut, FiMenu, FiMoon, FiSun, FiTarget, FiUser } from 'react-icons/fi';
import clsx from 'clsx';
import { DomainSearchForm } from '../features/domain-search/DomainSearchForm';
import { LogPanel } from '../features/activity/LogPanel';
import { useUIStore } from '../lib/uiStore';
import { supabaseClient } from '../lib/supabaseClient';
import { useAuthContext } from '../features/auth/useAuthContext';
import { SubscriptionGate } from '../features/billing/SubscriptionGate';
import { useSubscriptionStatus } from '../features/billing/useSubscriptionStatus';

export const AppShell = (): JSX.Element => {
  const { user } = useAuthContext();
  const subscription = useSubscriptionStatus();
  const { isSidebarOpen, toggleSidebar, isLogPanelOpen, toggleLogPanel, theme, setTheme } = useUIStore();

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
  }, [theme]);

  const handleSignOut = async () => {
    await supabaseClient.auth.signOut();
    window.location.reload();
  };

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900 transition dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/80 backdrop-blur dark:border-slate-800 dark:bg-slate-950/80">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-4">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={toggleSidebar}
              className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-slate-300 text-slate-600 hover:border-brand/50 hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40 dark:border-slate-700 dark:text-slate-200 lg:hidden"
              aria-label="Toggle navigation"
            >
              <FiMenu className="h-5 w-5" aria-hidden />
            </button>
            <div>
              <h1 className="text-xl font-semibold">DotcomSeekr Domain Tracker</h1>
              <p className="text-sm text-slate-500 dark:text-slate-400">Monitor availability across registrars in real time</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <span className={clsx('inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-semibold', subscription.status?.isActive ? 'border-success/40 bg-success/10 text-success' : 'border-warning/40 bg-warning/10 text-warning')}>
              {subscription.status?.isActive ? 'Active subscription' : 'Trial mode'}
            </span>
            <button
              type="button"
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
              className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-slate-300 text-slate-600 hover:border-brand/50 hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40 dark:border-slate-700 dark:text-slate-200"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <FiSun className="h-5 w-5" aria-hidden /> : <FiMoon className="h-5 w-5" aria-hidden />}
            </button>
            <div className="flex items-center gap-2 rounded-full border border-slate-300 bg-white px-3 py-1 text-sm dark:border-slate-700 dark:bg-slate-900">
              <FiUser className="h-4 w-4 text-slate-400" aria-hidden />
              <span>{user?.email ?? 'Unknown user'}</span>
            </div>
            <button
              type="button"
              onClick={handleSignOut}
              className="inline-flex h-10 items-center justify-center gap-2 rounded-full border border-slate-300 px-3 text-sm font-medium text-slate-600 hover:border-danger/40 hover:text-danger focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-danger/40 dark:border-slate-700 dark:text-slate-200"
            >
              <FiLogOut className="h-4 w-4" aria-hidden />
              Sign out
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto grid max-w-7xl gap-6 px-4 py-6 lg:grid-cols-[280px,1fr,minmax(320px,360px)]">
        <aside
          className={clsx(
            'space-y-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm transition dark:border-slate-800 dark:bg-slate-900',
            isSidebarOpen ? 'block' : 'hidden lg:block',
          )}
        >
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-300">Quick Actions</h2>
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-300">
            <p className="flex items-center gap-2">
              <FiTarget className="h-4 w-4 text-brand" aria-hidden />
              Use Ctrl/Cmd + E to export results instantly.
            </p>
            <p className="mt-2 flex items-center gap-2">
              <FiTarget className="h-4 w-4 text-brand" aria-hidden />
              Sync registrar filters via the URL for deep links.
            </p>
            <p className="mt-2 flex items-center gap-2">
              <FiTarget className="h-4 w-4 text-brand" aria-hidden />
              Monitor new log entries from the live feed.
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 text-sm dark:border-slate-700 dark:bg-slate-950">
            <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-200">Need help?</h3>
            <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
              Reach out to support@dotcomseekr.com for onboarding, or visit the knowledge base for integration guides.
            </p>
          </div>
        </aside>

        <section className="space-y-6">
          <SubscriptionGate subscription={subscription}>
            <DomainSearchForm />
          </SubscriptionGate>
        </section>

        <section className={clsx('hidden lg:block', isLogPanelOpen ? 'lg:block' : 'lg:hidden')}>
          <LogPanel />
        </section>
      </main>

      <div className="fixed bottom-4 right-4 flex flex-col gap-2 lg:hidden">
        <button
          type="button"
          onClick={toggleLogPanel}
          className="inline-flex items-center gap-2 rounded-full bg-brand px-4 py-2 text-sm font-semibold text-white shadow-lg"
        >
          {isLogPanelOpen ? 'Hide log' : 'Show log'}
        </button>
      </div>
    </div>
  );
};
