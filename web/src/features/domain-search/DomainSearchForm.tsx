import { FormEvent, useEffect, useMemo, useState } from 'react';
import { FiDownload, FiSearch } from 'react-icons/fi';
import { useHotkeys } from 'react-hotkeys-hook';
import { saveAs } from 'file-saver';
import toast from 'react-hot-toast';
import { useSearchParams } from 'react-router-dom';
import { useDomainSearch } from './useDomainSearch';
import { useRegistrarStore } from '../registrars/store';
import { RegistrarSelect } from '../registrars/RegistrarSelect';
import { DomainResultsList } from './DomainResultsList';

export const DomainSearchForm = (): JSX.Element => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [query, setQuery] = useState(() => searchParams.get('q') ?? '');
  const { selected } = useRegistrarStore();
  const { triggerSearch, isPending, data, getCachedResult, exportResult } = useDomainSearch();

  useEffect(() => {
    const qp = searchParams.get('q');
    if (qp && qp !== query) {
      setQuery(qp);
    }
  }, [query, searchParams]);

  const effectiveResults = useMemo(() => data ?? getCachedResult(), [data, getCachedResult]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!query.trim()) {
      toast.error('Enter a domain keyword to search');
      return;
    }
    if (selected.length === 0) {
      toast.error('Select at least one registrar');
      return;
    }

    await triggerSearch({ query, registrars: selected });
    setSearchParams((params) => {
      params.set('q', query);
      return params;
    }, { replace: true });
  };

  const handleExport = async (format: 'csv' | 'json') => {
    if (!query.trim()) {
      toast.error('Run a search before exporting results');
      return;
    }
    if (selected.length === 0) {
      toast.error('Select at least one registrar before exporting');
      return;
    }
    try {
      const payload = { query, registrars: selected };
      const blob = await exportResult(format, payload);
      saveAs(blob, `domain-results-${Date.now()}.${format}`);
      toast.success(`Exported ${format.toUpperCase()} file`);
    } catch (error) {
      console.error(error);
    }
  };

  const handleCopyEmails = async () => {
    const results = effectiveResults?.results ?? [];
    const emails = results.map((result) => result.contactEmail).filter(Boolean) as string[];
    if (emails.length === 0) {
      toast.error('No email addresses found to copy.');
      return;
    }

    try {
      await navigator.clipboard.writeText(emails.join(', '));
      toast.success('Copied registrar emails to clipboard');
    } catch (error) {
      console.error(error);
      toast.error('Unable to copy emails');
    }
  };

  useHotkeys(
    'ctrl+e,meta+e',
    (event) => {
      event.preventDefault();
      void handleExport('csv');
    },
    [query, selected],
  );

  useHotkeys(
    'ctrl+c,meta+c',
    (event) => {
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) {
        return;
      }
      event.preventDefault();
      void handleCopyEmails();
    },
    [effectiveResults],
  );

  return (
    <section className="space-y-6">
      <form onSubmit={handleSubmit} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-col gap-4 md:flex-row md:items-end">
          <label className="flex-1">
            <span className="text-sm font-medium text-slate-600 dark:text-slate-300">Domain keywords</span>
            <div className="mt-2 flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-3 py-2 shadow-inner focus-within:border-brand focus-within:ring-2 focus-within:ring-brand/40 dark:border-slate-700 dark:bg-slate-950">
              <FiSearch className="h-5 w-5 text-slate-400" aria-hidden />
              <input
                type="text"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="e.g. dotcomseekr"
                className="flex-1 bg-transparent text-base text-slate-900 outline-none dark:text-slate-100"
                aria-label="Search domain keywords"
              />
            </div>
          </label>
          <div className="flex gap-3">
            <button
              type="button"
              onClick={() => handleExport('csv')}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 transition hover:border-brand/60 hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40 dark:border-slate-700 dark:text-slate-200"
            >
              <FiDownload className="h-4 w-4" aria-hidden />
              Export CSV
            </button>
            <button
              type="button"
              onClick={() => handleExport('json')}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 transition hover:border-brand/60 hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40 dark:border-slate-700 dark:text-slate-200"
            >
              <FiDownload className="h-4 w-4" aria-hidden />
              Export JSON
            </button>
            <button
              type="submit"
              className="inline-flex items-center gap-2 rounded-xl bg-brand px-6 py-2 text-sm font-semibold text-white shadow hover:bg-brand/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/80"
              disabled={isPending}
            >
              {isPending ? 'Searching…' : 'Search'}
            </button>
          </div>
        </div>
        <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
          Hotkeys: <kbd className="rounded bg-slate-200 px-1 dark:bg-slate-700">Ctrl/Cmd + E</kbd> to export CSV,{' '}
          <kbd className="rounded bg-slate-200 px-1 dark:bg-slate-700">Ctrl/Cmd + C</kbd> to copy registrar emails.
        </p>
      </form>

      <RegistrarSelect />

      <DomainResultsList
        results={effectiveResults?.results ?? []}
        isLoading={isPending}
        query={query}
      />
    </section>
  );
};
