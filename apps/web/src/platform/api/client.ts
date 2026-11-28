import createClient, { type Middleware } from "openapi-fetch";
import type { components, paths } from "@/platform/api/schema";
import { readStored, STORAGE_KEYS } from "@/platform/storage";

export type Schemas = components["schemas"];
export type ErrorCode = Schemas["ErrorCode"];

const GUEST_PATHS = ["/signin/", "/auth/confirm/", "/account/delete/"];

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: ErrorCode | "network_error",
    readonly email: string | null = null,
  ) {
    super(code);
  }
}

type ErrorBody = { error?: { code?: ErrorCode }; email?: string | null };

export function signInPath(): string {
  return readStored("session", STORAGE_KEYS.lastEmail) ? "/signin/?expired=1" : "/signin/";
}

export const routeToSignIn: Middleware = {
  onResponse({ response }) {
    const onGuestPage = GUEST_PATHS.some((path) => window.location.pathname.startsWith(path));
    if (response.status === 401 && !onGuestPage) window.location.replace(signInPath());
    return undefined;
  },
};

export const api = createClient<paths>({ credentials: "same-origin" });
api.use(routeToSignIn);

type Result<T> = { data?: T; error?: unknown; response: Response };

export function unwrap<T>(result: Result<T>): T {
  if (result.error !== undefined || !result.response.ok) {
    const body = (result.error ?? {}) as ErrorBody;
    throw new ApiError(result.response.status, body.error?.code ?? "http_error", body.email ?? null);
  }
  return result.data as T;
}

export function stepTag<S extends 1 | 2 | 3>(step: S): `${S}` {
  // WHY: openapi-typescript types this discriminator as its mapping key ("1"); the API only accepts the integer.
  return step as unknown as `${S}`;
}

export async function call<T>(request: Promise<Result<T>>): Promise<T> {
  try {
    return unwrap(await request);
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(0, "network_error");
  }
}
