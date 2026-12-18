import SECURITY_HEADERS from "./headers.json";

export interface Env {
  ASSETS: Fetcher;
  API_ORIGIN: string;
  ORIGIN_AUTH: string;
  AUTH_LIMITER: RateLimit;
  API_LIMITER: RateLimit;
}

const STRICT_PATHS = ["/api/auth/", "/api/me/deletion", "/api/account/reminder-link/"];
export const RETRY_AFTER_SECONDS = "60";

async function sha256(value: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}

export async function withinLimit(request: Request, env: Env): Promise<boolean> {
  const path = new URL(request.url).pathname;
  const ip = request.headers.get("cf-connecting-ip") ?? "unknown";
  if (STRICT_PATHS.some((prefix) => path.startsWith(prefix))) {
    return (await env.AUTH_LIMITER.limit({ key: `ip:${ip}` })).success;
  }
  const cookie = request.headers.get("cookie");
  const key = cookie ? `session:${await sha256(cookie)}` : `ip:${ip}`;
  return (await env.API_LIMITER.limit({ key })).success;
}

export function rateLimited(): Response {
  return Response.json(
    { error: { code: "rate_limited", message: "too many requests" } },
    { status: 429, headers: { "Retry-After": RETRY_AFTER_SECONDS, "Cache-Control": "no-store" } },
  );
}

export function toOrigin(request: Request, env: Env): Request {
  const url = new URL(request.url);
  const forwarded = new Request(new URL(url.pathname + url.search, env.API_ORIGIN), request);
  forwarded.headers.delete("x-client-ip");
  const clientIp = request.headers.get("cf-connecting-ip");
  if (clientIp) {
    forwarded.headers.set("x-client-ip", clientIp);
  }
  forwarded.headers.set("x-origin-auth", env.ORIGIN_AUTH);
  return forwarded;
}

export function secured(response: Response): Response {
  const copy = new Response(response.body, response);
  for (const [name, value] of Object.entries(SECURITY_HEADERS)) {
    copy.headers.set(name, value);
  }
  return copy;
}

export default {
  async fetch(request, env) {
    const isApi = new URL(request.url).pathname.startsWith("/api/");
    if (!isApi) {
      return secured(await env.ASSETS.fetch(request));
    }
    if (!(await withinLimit(request, env))) {
      return secured(rateLimited());
    }
    return secured(await fetch(toOrigin(request, env), { redirect: "manual" }));
  },
} satisfies ExportedHandler<Env>;
