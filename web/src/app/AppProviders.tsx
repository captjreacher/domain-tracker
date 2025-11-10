import React, { PropsWithChildren, useMemo } from "react";
import { BrowserRouter } from "react-router-dom";
import { Toaster } from "react-hot-toast";
import { QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "../features/auth/AuthProvider";
import { queryClient } from "./queryClient";

// Dynamically import ReactQueryDevtools
const isDevelopment = import.meta.env.DEV;

const ReactQueryDevtoolsLazy = React.lazy(() =>
  import("@tanstack/react-query-devtools").then((module) => ({
    default: module.ReactQueryDevtools,
  }))
);

const Devtools = (): JSX.Element | null => {
  if (!isDevelopment) {
    return null;
  }

  return (
    <React.Suspense fallback={null}>
      <ReactQueryDevtoolsLazy initialIsOpen={false} client={queryClient} />
    </React.Suspense>
  );
};

export const AppProviders = ({ children }: PropsWithChildren): JSX.Element => {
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
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AuthProvider>
          {children}
          <Toaster {...toasterOptions} />
          <Devtools />
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  );
};
