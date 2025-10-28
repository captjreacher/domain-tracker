import { FiAlertTriangle, FiCheck, FiInfo, FiXCircle } from 'react-icons/fi';
import clsx from 'clsx';
import { useActivityStore } from './store';
import { useActivityStream } from './useActivityStream';

const levelStyles = {
  default: 'border-slate-200 bg-white text-slate-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200',
  success: 'border-success/40 bg-success/10 text-success dark:border-success/20',
  warning: 'border-warning/40 bg-warning/10 text-warning dark:border-warning/20',
  error: 'border-danger/40 bg-danger/10 text-danger dark:border-danger/20',
} as const;

const levelIcon = {
  default: <FiInfo className="h-4 w-4" aria-hidden />,
  success: <FiCheck className="h-4 w-4" aria-hidden />,
  warning: <FiAlertTriangle className="h-4 w-4" aria-hidden />,
  error: <FiXCircle className="h-4 w-4" aria-hidden />,
} as const;

export const LogPanel = (): JSX.Element => {
  const entries = useActivityStore((state) => state.entries);
  const clear = useActivityStore((state) => state.clear);
  useActivityStream();

  return (
    <aside className="flex h-full flex-col rounded-2xl border border-slate-200 bg-slate-50 p-4 shadow-inner dark:border-slate-800 dark:bg-slate-950">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-300">Activity Log</h2>
        <button
          type="button"
          onClick={clear}
          className="text-xs font-medium text-brand hover:underline"
        >
          Clear
        </button>
      </div>
      <div className="flex-1 space-y-3 overflow-y-auto pr-2">
        {entries.length === 0 ? (
          <p className="text-sm text-slate-500 dark:text-slate-300">Waiting for updates…</p>
        ) : (
          entries.map((entry) => (
            <div
              key={entry.id}
              className={clsx(
                'rounded-xl border px-3 py-2 text-sm shadow-sm transition hover:shadow',
                levelStyles[entry.level],
              )}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  {levelIcon[entry.level]}
                  <span className="font-medium">{entry.message}</span>
                </div>
                <time className="text-xs text-slate-400 dark:text-slate-500" dateTime={entry.timestamp}>
                  {new Date(entry.timestamp).toLocaleTimeString()}
                </time>
              </div>
              {(entry.domain || entry.registrar) && (
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {entry.domain && <span className="mr-2">Domain: {entry.domain}</span>}
                  {entry.registrar && <span>Registrar: {entry.registrar}</span>}
                </p>
              )}
            </div>
          ))
        )}
      </div>
    </aside>
  );
};
