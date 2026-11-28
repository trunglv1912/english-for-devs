import { readStored, STORAGE_KEYS, writeStored } from "@/platform/storage";

const RETURN_ROUTES = ["/today/", "/settings/"] as const;

function isReturnRoute(path: string | null): path is (typeof RETURN_ROUTES)[number] {
  return RETURN_ROUTES.some((route) => route === path);
}

export function signInPath(): string {
  return readStored("session", STORAGE_KEYS.lastEmail) ? "/signin/?expired=1" : "/signin/";
}

export function rememberReturn(pathname: string): void {
  if (isReturnRoute(pathname)) writeStored("session", STORAGE_KEYS.returnTo, pathname);
}

export function returnTarget(home: string): string {
  const stored = readStored("session", STORAGE_KEYS.returnTo);
  return home === "/today/" && isReturnRoute(stored) ? stored : home;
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
