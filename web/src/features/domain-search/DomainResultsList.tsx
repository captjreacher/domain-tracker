import { DomainResult } from './types';
import { DomainResultCard } from './DomainResultCard';

export const DomainResultsList = ({
  results,
  isLoading,
  query,
}: {
  results: DomainResult[];
  isLoading: boolean;
  query: string;
}): JSX.Element => {
  if (isLoading) {
    return (
      <div className="flex items-center justify-center rounded-2xl border border-dashed border-slate-300 p-12 dark:border-slate-700">
        <p className="text-sm text-slate-500 dark:text-slate-300">Searching for domains…</p>
      </div>
    );
  }

  if (results.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 p-12 text-center dark:border-slate-700">
        <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-100">No domains found</h3>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
          Try adjusting your search terms or registrar filters for “{query}”.
        </p>
      </div>
    );
  }

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {results.map((result) => (
        <DomainResultCard key={result.id} result={result} />
      ))}
    </div>
  );
};
