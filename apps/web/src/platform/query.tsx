"use client";

import { notifyManager, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useRef, useState, type ReactNode } from "react";
import { ApiError } from "@/platform/api/client";
import { usePageRestore } from "@/platform/effects";

// WHY: optimistic cache writes must reach controlled inputs before the browser paints, or a tapped radio or switch flips back for a frame.
notifyManager.setScheduler(queueMicrotask);

function retryable(failures: number, error: unknown): boolean {
  const clientError = error instanceof ApiError && error.status >= 400 && error.status < 500;
  return !clientError && failures < 2;
}

export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: retryable, refetchOnWindowFocus: false },
      mutations: { retry: false },
    },
  });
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
