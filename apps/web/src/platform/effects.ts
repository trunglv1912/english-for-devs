import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type RefObject } from "react";
import { forgetReturn } from "@/platform/navigation";
import { applyAppearance, isAppearance } from "@/platform/theme";

export function useRedirect(target: string | null, mode: "replace" | "push" = "replace"): void {
  const router = useRouter();
  useEffect(() => {
    if (!target) return;
    if (!target.startsWith("/signin/")) forgetReturn();
    if (mode === "push") router.push(target);
    else router.replace(target);
  }, [router, target, mode]);
}

export function useCountdown(seconds: number, restartKey: number): number {
  const [count, setCount] = useState({ key: restartKey, left: seconds });
  if (count.key !== restartKey) setCount({ key: restartKey, left: seconds });
  useEffect(() => {
    const startedAt = Date.now();
    const timer = window.setInterval(() => {
      const left = Math.max(0, seconds - Math.floor((Date.now() - startedAt) / 1000));
      setCount({ key: restartKey, left });
      if (left === 0) window.clearInterval(timer);
    }, 250);
    return () => window.clearInterval(timer);
  }, [seconds, restartKey]);
  return count.key === restartKey ? count.left : seconds;
}

export function useFocusOnChange<T extends HTMLElement>(key: unknown, onMount = false): RefObject<T | null> {
  const ref = useRef<T>(null);
  const first = useRef(!onMount);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    ref.current?.focus();
  }, [key]);
  return ref;
}

export function useFocusOnLaterChange<T extends HTMLElement>(key: string | null): RefObject<T | null> {
  const ref = useRef<T>(null);
  const seen = useRef<string | null>(null);
  useEffect(() => {
    if (key === null || seen.current === key) return;
    const first = seen.current === null;
    seen.current = key;
    if (!first) ref.current?.focus();
  }, [key]);
  return ref;
}

export function useScrollIntoView<T extends HTMLElement>(key: unknown): RefObject<T | null> {
  const ref = useRef<T>(null);
  useEffect(() => {
    ref.current?.scrollIntoView({ block: "nearest" });
  }, [key]);
  return ref;
}

export function usePageRestore(onRestore: () => void): void {
  useEffect(() => {
    const restore = (event: PageTransitionEvent) => {
      if (event.persisted) onRestore();
    };
    window.addEventListener("pageshow", restore);
    return () => window.removeEventListener("pageshow", restore);
  }, [onRestore]);
}

export function deviceTimezone(): string | null {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || null;
  } catch {
    return null;
  }
}

function sameZone(saved: string, device: string): boolean {
  try {
    return new Intl.DateTimeFormat("en", { timeZone: saved }).resolvedOptions().timeZone === device;
  } catch {
    return saved === device;
  }
}

export function useTimezoneSync(saved: string | undefined, send: (timezone: string) => void): void {
  const sent = useRef(false);
  useEffect(() => {
    const device = deviceTimezone();
    // WHY: browsers report ICU names, so Asia/Ho_Chi_Minh comes back as Asia/Saigon; compare the zone, not the spelling.
    if (sent.current || !saved || !device || sameZone(saved, device)) return;
    sent.current = true;
    send(device);
  }, [saved, send]);
}

export function useFocusAfterRender(): (id: string) => void {
  const pending = useRef<string | null>(null);
  useEffect(() => {
    if (!pending.current) return;
    document.getElementById(pending.current)?.focus();
    pending.current = null;
  });
  return (id) => {
    pending.current = id;
  };
}

export function useStartOnce(start: () => void, enabled = true): void {
  const started = useRef(false);
  useEffect(() => {
    if (started.current || !enabled) return;
    started.current = true;
    start();
  }, [start, enabled]);
}

export function useForgetParam(name: string, when: boolean): void {
  useEffect(() => {
    if (!when) return;
    const url = new URL(window.location.href);
    if (!url.searchParams.has(name)) return;
    url.searchParams.delete(name);
    window.history.replaceState(window.history.state, "", `${url.pathname}${url.search}${url.hash}`);
  }, [name, when]);
}

export function useFocusOnMount<T extends HTMLElement>(): RefObject<T | null> {
  const ref = useRef<T>(null);
  useEffect(() => {
    ref.current?.focus();
  }, []);
  return ref;
}

export function useAppearance(appearance: string | undefined): void {
  useEffect(() => {
    if (isAppearance(appearance)) applyAppearance(appearance);
  }, [appearance]);
}
