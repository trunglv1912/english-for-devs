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

type Keys = readonly (readonly string[])[];

function queryConflicts(area: unknown): Keys {
  if (area === "study") return [queryKeys.today];
  return area === "tenses" ? [queryKeys.tensePath] : [];
}

function mutationConflicts(scope: string | undefined): Keys {
  if (scope === "study") return [queryKeys.study];
  if (scope === "started") return [queryKeys.today];
  if (scope === "tenses") return [queryKeys.tenses];
  if (scope === "phrases") return [queryKeys.phrases];
  return scope === "practice" ? [queryKeys.practice, queryKeys.tenses] : [];
}

function refreshAfter(client: QueryClient, error: unknown, conflictKeys: Keys): void {
  if (!(error instanceof ApiError)) return;
  if (error.code === "onboarding_required") void client.invalidateQueries({ queryKey: queryKeys.me });
  if (error.status === 409) for (const queryKey of conflictKeys) void client.invalidateQueries({ queryKey });
}

export function createQueryClient(): QueryClient {
  const client: QueryClient = new QueryClient({
    queryCache: new QueryCache({
      onError: (error, query) => refreshAfter(client, error, queryConflicts(query.queryKey[0])),
    }),
    mutationCache: new MutationCache({
      onError: (error, _variables, _context, mutation) => refreshAfter(client, error, mutationConflicts(mutation.options.scope?.id)),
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
