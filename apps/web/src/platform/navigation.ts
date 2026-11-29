import { readStored, STORAGE_KEYS, writeStored } from "@/platform/storage";

const RETURN_ROUTES = ["/today/", "/session/", "/learn/tenses/", "/settings/"] as const;

function isReturnRoute(path: string | null): path is (typeof RETURN_ROUTES)[number] {
  return RETURN_ROUTES.some((route) => route === path);
}

export function signInPath(): string {
  return readStored("session", STORAGE_KEYS.lastEmail) ? "/signin/?expired=1" : "/signin/";
}

const RETURN_ALIASES: Record<string, string> = { "/session/done/": "/today/", "/learn/": "/learn/tenses/" };

export function rememberReturn(pathname: string): void {
  const route = RETURN_ALIASES[pathname] ?? pathname;
  if (isReturnRoute(route)) writeStored("session", STORAGE_KEYS.returnTo, route);
}

export function rememberedReturn(): string | null {
  const stored = readStored("session", STORAGE_KEYS.returnTo);
  return isReturnRoute(stored) ? stored : null;
}

export function returnTarget(home: string, remembered: string | null): string {
  return home === "/today/" && remembered ? remembered : home;
}

export function rememberEmail(email: string): void {
  writeStored("session", STORAGE_KEYS.lastEmail, email);
}

export function forgetReturn(): void {
  writeStored("session", STORAGE_KEYS.returnTo, null);
}

export function leaveToSignIn(): void {
  writeStored("session", STORAGE_KEYS.lastEmail, null);
  forgetReturn();
  window.location.assign("/signin/");
}
