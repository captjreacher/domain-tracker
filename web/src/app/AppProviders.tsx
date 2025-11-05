import { PropsWithChildren, useEffect, useMemo, useState } from 'react';
import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'react-hot-toast';
import { AuthProvider } from '../features/auth/AuthProvider';
import type { ComponentProps, ComponentType } from 'react';

type ReactQueryDevtoolsModule = typeof import('@tanstack/react-query-devtools');
type ReactQueryDevtoolsComponent = ReactQueryDevtoolsModule['ReactQueryDevtools'];
type ReactQueryDevtoolsProps = ComponentProps<ReactQueryDevtoolsComponent>;

const ReactQueryDevtoolsLoader = (): JSX.Element | null => {
  const [Devtools, setDevtools] = useState<ComponentType<ReactQueryDevtoolsProps> | null>(
    null,
  );

  useEffect(() => {
    if (!import.meta.env.DEV) {
      return;
    }

    let isMounted = true;

    import('@tanstack/react-query-devtools')
      .then((module: ReactQueryDevtoolsModule) => {
        if (isMounted) {
          setDevtools(() => module.ReactQueryDevtools);
        }
      })
      .catch((error) => {
        console.warn('Failed to load React Query Devtools.', error);
      });

    return () => {
      isMounted = false;
    };
  }, []);

  if (!Devtools) {
    return null;
  }

  return <Devtools initialIsOpen={false} position="bottom-right" />;
};

export const AppProviders = ({ children }: PropsWithChildren): JSX.Element => {
  const [queryClient] = useState(() => new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 1000 * 60,
        refetchOnWindowFocus: false,
        retry: 1,
      },
    },
  }));

  const toasterOptions = useMemo(() => ({
    position: 'top-right' as const,
    toastOptions: {
      className: 'bg-slate-900 text-white dark:bg-slate-200 dark:text-slate-900',
    },
  }), []);

  return (
    <BrowserRouter>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          {children}
          <Toaster {...toasterOptions} />
        </AuthProvider>
        <ReactQueryDevtoolsLoader />
      </QueryClientProvider>
    </BrowserRouter>
  );
};
