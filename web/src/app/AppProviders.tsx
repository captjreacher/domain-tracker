import React, { PropsWithChildren, useMemo, useState } from "react";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "react-hot-toast";
import { AuthProvider } from "../features/auth/AuthProvider";

// Dynamically import ReactQueryDevtools
const ReactQueryDevtools =
  process.env.NODE_ENV === "development"
    ? React.lazy(() =>
        import("@tanstack/react-query-devtools").then((module) => ({
          default: module.ReactQueryDevtools,
        }))
      )
    : () => null; // Render nothing in production

export const AppProviders = ({ children }: PropsWithChildren): JSX.Element => {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 1000 * 60,
            refetchOnWindowFocus: false,
            retry: 1,
          },
        },
      })
  );

  const toasterOptions = useMemo(
    () => ({
      position: "top-right" as const,
      toastOptions: {
        className:
          "bg-slate-900 text-white dark:bg-slate-200 dark:text-slate-900",
      },
    }),
    []
  );

  return (
    <BrowserRouter>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          {children}
          <Toaster {...toasterOptions} />
          {process.env.NODE_ENV === "development" && (
            <React.Suspense fallback={null}>
              <ReactQueryDevtools initialIsOpen={false} />
            </React.Suspense>
          )}
        </AuthProvider>
      </QueryClientProvider>
    </BrowserRouter>
  );
};