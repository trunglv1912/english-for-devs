"use client";

import { MutationCache, notifyManager, QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useRef, useState, type ReactNode } from "react";
import { ApiError } from "@/platform/api/client";
import { queryKeys } from "@/platform/api/queries";
import { usePageRestore } from "@/platform/effects";

// WHY: optimistic cache writes must reach controlled inputs before the browser paints, or a tapped radio or switch flips back for a frame.
notifyManager.setScheduler(queueMicrotask);

function retryable(failures: number, error: unknown): boolean {
  const clientError = error instanceof ApiError && error.status >= 400 && error.status < 500;
  return !clientError && failures < 2;
}

function refreshAfter(client: QueryClient, error: unknown, conflictKey: readonly string[] | null): void {
  if (!(error instanceof ApiError)) return;
  if (error.code === "onboarding_required") void client.invalidateQueries({ queryKey: queryKeys.me });
  if (error.status === 409 && conflictKey) void client.invalidateQueries({ queryKey: conflictKey });
}

export function createQueryClient(): QueryClient {
  const client: QueryClient = new QueryClient({
    queryCache: new QueryCache({
      onError: (error, query) => refreshAfter(client, error, query.queryKey[0] === "study" ? queryKeys.today : null),
    }),
    mutationCache: new MutationCache({
      onError: (error, _variables, _context, mutation) => refreshAfter(client, error, mutation.options.scope?.id === "study" ? queryKeys.study : null),
    }),
    defaultOptions: {
      queries: { retry: retryable, refetchOnWindowFocus: false },
      mutations: { retry: false },
    },
  });
  return client;
}

export function useSingleFlight(): (run: () => Promise<unknown>) => void {
  const busy = useRef(false);
  return (run) => {
    if (busy.current) return;
    busy.current = true;
    run()
      .catch(() => undefined)
      .finally(() => {
        busy.current = false;
      });
  };
}

export function QueryProvider({ children }: { children: ReactNode }) {
  const [client] = useState(createQueryClient);
  const [recheck] = useState(() => () => void client.resetQueries());
  usePageRestore(recheck);
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
