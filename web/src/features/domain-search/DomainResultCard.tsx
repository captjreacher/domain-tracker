import { KeyboardEvent, MouseEvent, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { FiCheckCircle, FiClock, FiExternalLink, FiInfo, FiMail, FiMoreVertical, FiXCircle } from 'react-icons/fi';
import clsx from 'clsx';
import toast from 'react-hot-toast';
import { DomainResult } from './types';
import { ContextMenu, ContextMenuItem } from '../../components/ContextMenu';

const statusConfig: Record<DomainResult['status'], { label: string; icon: JSX.Element; badgeClass: string }> = {
  available: {
    label: 'Available',
    icon: <FiCheckCircle className="h-5 w-5 text-success" aria-hidden />,
    badgeClass: 'bg-success/10 text-success border-success/50',
  },
  registered: {
    label: 'Registered',
    icon: <FiXCircle className="h-5 w-5 text-danger" aria-hidden />,
    badgeClass: 'bg-danger/10 text-danger border-danger/40',
  },
  unknown: {
    label: 'Unknown',
    icon: <FiInfo className="h-5 w-5 text-slate-500" aria-hidden />,
    badgeClass: 'bg-slate-200 text-slate-600 border-slate-300 dark:bg-slate-800 dark:text-slate-200 dark:border-slate-700',
  },
  error: {
    label: 'Error',
    icon: <FiInfo className="h-5 w-5 text-danger" aria-hidden />,
    badgeClass: 'bg-danger/10 text-danger border-danger/40',
  },
};

const formatCurrency = (amount?: number, currency = 'USD') => {
  if (!amount) return '—';
  return new Intl.NumberFormat(undefined, {
    style: 'currency',
    currency,
    maximumFractionDigits: 2,
  }).format(amount);
};

const formatDate = (value?: string) => {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
};

export const DomainResultCard = ({ result }: { result: DomainResult }): JSX.Element => {
  const status = useMemo(() => statusConfig[result.status ?? 'unknown'], [result.status]);
  const [menuPosition, setMenuPosition] = useState<{ x: number; y: number } | null>(null);
  const cardRef = useRef<HTMLElement | null>(null);

  const closeMenu = useCallback(() => setMenuPosition(null), []);

  const handleCopyEmail = useCallback(async () => {
    if (!result.contactEmail) {
      toast.error('No contact email found for this domain.');
      return;
    }

    try {
      await navigator.clipboard.writeText(result.contactEmail);
      toast.success('Email copied to clipboard');
    } catch (error) {
      console.error(error);
      toast.error('Unable to copy email');
    }
  }, [result.contactEmail]);

  const handleOpenRegistrar = useCallback(() => {
    if (result.link) {
      window.open(result.link, '_blank', 'noopener');
    } else {
      toast.error('Registrar link unavailable');
    }
  }, [result.link]);

  useEffect(() => {
    const node = cardRef.current;
    if (!node) {
      return;
    }

    const handleContextMenu = (event: globalThis.MouseEvent) => {
      event.preventDefault();
      setMenuPosition({ x: event.clientX, y: event.clientY });
    };

    node.addEventListener('contextmenu', handleContextMenu);

    return () => {
      node.removeEventListener('contextmenu', handleContextMenu);
    };
  }, []);

  const openMenuFromButton = useCallback((event: MouseEvent<HTMLButtonElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    setMenuPosition({ x: rect.left + rect.width / 2, y: rect.bottom + 8 });
  }, []);

  const handleMenuButtonKeyDown = useCallback((event: KeyboardEvent<HTMLButtonElement>) => {
    if ((event.shiftKey && event.key === 'F10') || event.key === 'ContextMenu') {
      event.preventDefault();
      const rect = event.currentTarget.getBoundingClientRect();
      setMenuPosition({ x: rect.left + rect.width / 2, y: rect.bottom + 8 });
    }
  }, []);

  const menuItems: ContextMenuItem[] = useMemo(
    () => [
      {
        label: 'Visit registrar',
        icon: <FiExternalLink className="h-4 w-4" aria-hidden />,
        onSelect: handleOpenRegistrar,
        shortcut: 'Shift+F10',
      },
      {
        label: 'Copy contact email',
        icon: <FiMail className="h-4 w-4" aria-hidden />,
        onSelect: handleCopyEmail,
        shortcut: 'Ctrl/Cmd + C',
      },
    ],
    [handleCopyEmail, handleOpenRegistrar],
  );

  return (
    <article
      ref={cardRef}
      className="flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md focus-within:shadow-lg dark:border-slate-800 dark:bg-slate-900"
      aria-label={`Domain result for ${result.domain}`}
    >
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-xl font-semibold text-slate-900 dark:text-white">{result.domain}</h3>
          <p className="text-sm text-slate-500 dark:text-slate-400">{result.registrar}</p>
        </div>
        <div className="flex items-center gap-2">
          <span
            className={clsx(
              'inline-flex items-center gap-2 rounded-full border px-3 py-1 text-sm font-medium',
              status.badgeClass,
            )}
          >
            {status.icon}
            {status.label}
          </span>
          <button
            type="button"
            onClick={openMenuFromButton}
            onKeyDown={handleMenuButtonKeyDown}
            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-slate-300 text-slate-500 transition hover:border-brand/60 hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40 dark:border-slate-700 dark:text-slate-300"
            aria-haspopup="menu"
            aria-expanded={menuPosition !== null}
            aria-label={`Open actions menu for ${result.domain}`}
          >
            <FiMoreVertical className="h-4 w-4" aria-hidden />
          </button>
        </div>
      </header>

      <dl className="grid grid-cols-2 gap-4 text-sm text-slate-600 dark:text-slate-300 sm:grid-cols-4">
        <div>
          <dt className="font-medium uppercase tracking-wide text-xs text-slate-500 dark:text-slate-400">Price</dt>
          <dd className="mt-1 text-base font-semibold text-slate-900 dark:text-white">{formatCurrency(result.price, result.currency)}</dd>
        </div>
        <div>
          <dt className="font-medium uppercase tracking-wide text-xs text-slate-500 dark:text-slate-400">Expires</dt>
          <dd className="mt-1 inline-flex items-center gap-1">
            <FiClock aria-hidden className="h-4 w-4 text-slate-400" />
            {formatDate(result.expiresAt)}
          </dd>
        </div>
        <div>
          <dt className="font-medium uppercase tracking-wide text-xs text-slate-500 dark:text-slate-400">Registrant</dt>
          <dd className="mt-1">{result.registrant ?? '—'}</dd>
        </div>
        <div>
          <dt className="font-medium uppercase tracking-wide text-xs text-slate-500 dark:text-slate-400">Email</dt>
          <dd className="mt-1 truncate" title={result.contactEmail ?? '—'}>
            {result.contactEmail ?? '—'}
          </dd>
        </div>
      </dl>

      {result.notes && (
        <p className="rounded-lg bg-slate-100 p-3 text-sm text-slate-600 dark:bg-slate-800/80 dark:text-slate-200">
          {result.notes}
        </p>
      )}

      <footer className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={handleOpenRegistrar}
          className="inline-flex items-center gap-2 rounded-full bg-brand px-4 py-2 text-sm font-medium text-white shadow hover:bg-brand/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/80"
        >
          <FiExternalLink className="h-4 w-4" aria-hidden />
          Visit Registrar
        </button>
        <button
          type="button"
          onClick={handleCopyEmail}
          className="inline-flex items-center gap-2 rounded-full border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 transition hover:border-brand/60 hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40 dark:border-slate-700 dark:text-slate-200"
        >
          <FiMail className="h-4 w-4" aria-hidden />
          Copy Email
        </button>
      </footer>

      {menuPosition && <ContextMenu items={menuItems} position={menuPosition} onClose={closeMenu} />}
    </article>
  );
};
