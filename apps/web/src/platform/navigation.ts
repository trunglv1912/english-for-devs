import { readStored, STORAGE_KEYS, writeStored } from "@/platform/storage";

const RETURN_ROUTES = ["/today/", "/session/", "/learn/tenses/", "/learn/phrases/", "/learn/practice/", "/settings/"] as const;

const UNIT_QUERY = /^\?unit=[ABC][12]-T-\d{2}$/;

function isReturnRoute(path: string | null): path is (typeof RETURN_ROUTES)[number] {
  return RETURN_ROUTES.some((route) => route === path);
}

function isReturnTarget(target: string | null): target is string {
  if (!target) return false;
  const query = target.indexOf("?");
  if (query < 0) return isReturnRoute(target);
  return target.startsWith("/learn/tenses/?") && UNIT_QUERY.test(target.slice(query));
}

export function signInPath(): string {
  return readStored("session", STORAGE_KEYS.lastEmail) ? "/signin/?expired=1" : "/signin/";
}

const RETURN_ALIASES: Record<string, string> = { "/session/done/": "/today/" };

export function rememberReturn(pathname: string, search = ""): void {
  const route = RETURN_ALIASES[pathname] ?? pathname;
  if (!isReturnRoute(route)) return;
  const target = route === "/learn/tenses/" && UNIT_QUERY.test(search) ? `${route}${search}` : route;
  writeStored("session", STORAGE_KEYS.returnTo, target);
}

export function rememberedReturn(): string | null {
  const stored = readStored("session", STORAGE_KEYS.returnTo);
  return isReturnTarget(stored) ? stored : null;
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
