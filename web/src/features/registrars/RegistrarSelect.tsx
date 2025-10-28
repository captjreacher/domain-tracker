import { useEffect, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { fetchRegistrars } from './api';
import { useRegistrarStore } from './store';
import { useAuthContext } from '../auth/useAuthContext';

const REGISTRARS_QUERY_KEY = ['registrars'];

const deriveDefaultRegistrars = (userRole: string | undefined, registrarIds: string[]): string[] => {
  if (!userRole) return registrarIds;
  if (registrarIds.length === 0) return [];

  switch (userRole.toLowerCase()) {
    case 'admin':
      return registrarIds;
    case 'qa':
      return registrarIds.filter((id) => id.includes('sandbox') || id.includes('test')) || registrarIds;
    case 'analyst':
      return registrarIds.slice(0, 2);
    default:
      return registrarIds.slice(0, 3);
  }
};

const selectionsMatch = (a: string[], b: string[]) => {
  if (a.length !== b.length) return false;
  const setB = new Set(b);
  return a.every((value) => setB.has(value));
};

export const RegistrarSelect = (): JSX.Element => {
  const { user } = useAuthContext();
  const { selected, setSelected } = useRegistrarStore();
  const [searchParams, setSearchParams] = useSearchParams();

  const { data: registrars = [], isLoading } = useQuery({
    queryKey: REGISTRARS_QUERY_KEY,
    queryFn: fetchRegistrars,
  });

  const registrarIds = useMemo(() => registrars.map((r) => r.id), [registrars]);

  useEffect(() => {
    const qp = searchParams.get('registrars');
    if (qp) {
      const parsed = qp.split(',').filter(Boolean);
      if (!selectionsMatch(selected, parsed)) {
        setSelected(parsed);
      }
      return;
    }

    if (selected.length === 0 && registrarIds.length > 0) {
      const userRole = (user?.app_metadata as { role?: string } | undefined)?.role ??
        (user?.user_metadata as { role?: string } | undefined)?.role;
      const defaults = deriveDefaultRegistrars(userRole, registrarIds);
      if (!selectionsMatch(selected, defaults)) {
        setSelected(defaults);
      }
      setSearchParams((params) => {
        const next = new URLSearchParams(params);
        next.set('registrars', defaults.join(','));
        return next;
      }, { replace: true });
    }
  }, [registrarIds, searchParams, selected, setSearchParams, setSelected, user]);

  const handleToggle = (registrarId: string) => {
    const nextSelection = selected.includes(registrarId)
      ? selected.filter((id) => id !== registrarId)
      : [...selected, registrarId];
    setSelected(nextSelection);
  };

  useEffect(() => {
    if (selected.length > 0) {
      setSearchParams((params) => {
        const next = new URLSearchParams(params);
        next.set('registrars', selected.join(','));
        return next;
      }, { replace: true });
    }
  }, [selected, setSearchParams]);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
          Registrars
        </h2>
        {isLoading && <span className="text-xs text-slate-400">Loading…</span>}
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {registrars.map((registrar) => (
          <button
            key={registrar.id}
            type="button"
            onClick={() => handleToggle(registrar.id)}
            className={`flex items-center gap-2 rounded-full border px-3 py-1 text-sm transition focus-visible:outline-none focus-visible:ring-2 ${selected.includes(registrar.id) ? 'border-brand bg-brand text-brand-foreground shadow-sm' : 'border-slate-300 text-slate-600 hover:border-brand/40 hover:text-brand dark:border-slate-700 dark:text-slate-300'}`}
            aria-pressed={selected.includes(registrar.id)}
          >
            {registrar.logoUrl ? (
              <img src={registrar.logoUrl} alt="" className="h-5 w-5 rounded-full object-cover" />
            ) : (
              <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-slate-200 text-xs font-bold text-slate-600 dark:bg-slate-700 dark:text-slate-200">
                {registrar.name.charAt(0)}
              </span>
            )}
            <span>{registrar.name}</span>
          </button>
        ))}
      </div>
    </div>
  );
};
