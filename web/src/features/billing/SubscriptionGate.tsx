import { PropsWithChildren } from 'react';
import { FiLock } from 'react-icons/fi';
import { useSubscriptionStatus } from './useSubscriptionStatus';

export type SubscriptionControls = ReturnType<typeof useSubscriptionStatus>;

type SubscriptionGateProps = PropsWithChildren<{
  subscription: SubscriptionControls;
}>;

export const SubscriptionGate = ({ children, subscription }: SubscriptionGateProps): JSX.Element => {
  const { status, isLoading, startCheckout, openBillingPortal } = subscription;

  if (isLoading) {
    return (
      <div className="flex h-full items-center justify-center rounded-2xl border border-dashed border-slate-300 p-12 text-slate-500 dark:border-slate-700 dark:text-slate-300">
        Checking subscription…
      </div>
    );
  }

  if (!status?.isActive) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-4 rounded-2xl border border-brand/40 bg-brand/5 p-10 text-center">
        <FiLock className="h-10 w-10 text-brand" aria-hidden />
        <div>
          <h2 className="text-2xl font-semibold text-slate-900 dark:text-white">Unlock premium monitoring</h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
            Subscribe to access bulk domain search, registrar exports, and live log streaming.
          </p>
        </div>
        <div className="flex flex-wrap items-center justify-center gap-3">
          <button
            type="button"
            onClick={() => startCheckout()}
            className="rounded-full bg-brand px-6 py-2 text-sm font-semibold text-white shadow hover:bg-brand/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/80"
          >
            Start subscription
          </button>
          <button
            type="button"
            onClick={() => openBillingPortal()}
            className="rounded-full border border-brand px-6 py-2 text-sm font-semibold text-brand hover:bg-brand/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40"
          >
            Manage billing
          </button>
        </div>
      </div>
    );
  }

  return <>{children}</>;
};
