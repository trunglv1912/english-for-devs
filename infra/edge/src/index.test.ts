import { afterEach, describe, expect, it, vi } from "vitest";
import worker, { secured, toOrigin, withinLimit, type Env } from "./index";

const SECRET = "edge-secret-for-tests-only-0123456789";

function limiter(success = true): RateLimit {
  return { limit: vi.fn(async () => ({ success })) } as unknown as RateLimit;
}

function env(assets: Response = new Response("page"), limiters: Partial<Env> = {}): Env {
  return {
    API_ORIGIN: "http://api.internal:8080",
    ORIGIN_AUTH: SECRET,
    ASSETS: { fetch: vi.fn(async () => assets) } as unknown as Fetcher,
    AUTH_LIMITER: limiter(),
    API_LIMITER: limiter(),
    ...limiters,
  };
}

function call(request: Request, bindings: Env): Promise<Response> {
  return worker.fetch(request as Parameters<typeof worker.fetch>[0], bindings);
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("toOrigin", () => {
  it("keeps the path and query and targets API_ORIGIN", () => {
    const forwarded = toOrigin(new Request("https://localhost:8443/api/health?x=1"), env());
    expect(forwarded.url).toBe("http://api.internal:8080/api/health?x=1");
  });

  it("replaces a spoofed X-Origin-Auth with the secret", () => {
    const request = new Request("https://localhost:8443/api/me", { headers: { "x-origin-auth": "forged" } });
    expect(toOrigin(request, env()).headers.get("x-origin-auth")).toBe(SECRET);
  });

  it("sets X-Client-IP from CF-Connecting-IP only", () => {
    const request = new Request("https://localhost:8443/api/me", {
      headers: { "x-client-ip": "198.51.100.7", "cf-connecting-ip": "203.0.113.9" },
    });
    expect(toOrigin(request, env()).headers.get("x-client-ip")).toBe("203.0.113.9");
  });

  it("drops X-Client-IP when there is no CF-Connecting-IP", () => {
    const request = new Request("https://localhost:8443/api/me", { headers: { "x-client-ip": "198.51.100.7" } });
    expect(toOrigin(request, env()).headers.has("x-client-ip")).toBe(false);
  });

  it("keeps the method, body and cookies", async () => {
    const request = new Request("https://localhost:8443/api/auth/link", {
      method: "POST",
      body: '{"email":"minh.tran@example.com"}',
      headers: { cookie: "a=b", "content-type": "application/json" },
    });
    const forwarded = toOrigin(request, env());
    expect(forwarded.method).toBe("POST");
    expect(forwarded.headers.get("cookie")).toBe("a=b");
    expect(await forwarded.text()).toBe('{"email":"minh.tran@example.com"}');
  });
});

describe("secured", () => {
  it("adds every security header and keeps status and body", async () => {
    const response = secured(new Response("hi", { status: 418, headers: { "x-app": "1" } }));
    expect(response.status).toBe(418);
    expect(await response.text()).toBe("hi");
    expect(response.headers.get("x-app")).toBe("1");
    expect(response.headers.get("referrer-policy")).toBe("no-referrer");
    expect(response.headers.get("x-content-type-options")).toBe("nosniff");
    expect(response.headers.get("x-frame-options")).toBe("DENY");
    expect(response.headers.get("strict-transport-security")).toMatch(/^max-age=\d+/);
    expect(response.headers.get("permissions-policy")).toContain("camera=()");
  });
});

describe("fetch", () => {
  it("proxies /api/* to the origin without following redirects", async () => {
    const origin = vi.fn(async () => new Response(null, { status: 302, headers: { location: "/x" } }));
    vi.stubGlobal("fetch", origin);
    const response = await call(new Request("https://localhost:8443/api/health"), env());
    expect(response.status).toBe(302);
    expect(origin).toHaveBeenCalledWith(expect.any(Request), { redirect: "manual" });
    expect(response.headers.get("referrer-policy")).toBe("no-referrer");
  });

  it("serves anything else from the assets with the security headers", async () => {
    const origin = vi.fn();
    vi.stubGlobal("fetch", origin);
    const bindings = env();
    const response = await call(new Request("https://localhost:8443/apiary"), bindings);
    expect(await response.text()).toBe("page");
    expect(bindings.ASSETS.fetch).toHaveBeenCalledOnce();
    expect(origin).not.toHaveBeenCalled();
    expect(response.headers.get("x-frame-options")).toBe("DENY");
  });
});

describe("rate limit", () => {
  it("limits sign-in, deletion and reminder links by client IP", async () => {
    for (const path of ["/api/auth/link", "/api/me/deletion/confirm", "/api/account/reminder-link/read"]) {
      const bindings = env();
      const request = new Request(`https://localhost:8443${path}`, { headers: { "cf-connecting-ip": "203.0.113.9" } });
      expect(await withinLimit(request, bindings)).toBe(true);
      expect(bindings.AUTH_LIMITER.limit).toHaveBeenCalledWith({ key: "ip:203.0.113.9" });
      expect(bindings.API_LIMITER.limit).not.toHaveBeenCalled();
    }
  });

  it("limits the rest of the API by a hash of the session cookie, never the cookie itself", async () => {
    const bindings = env();
    const request = new Request("https://localhost:8443/api/me", { headers: { cookie: "efd_session=secret-token" } });
    await withinLimit(request, bindings);
    const key = vi.mocked(bindings.API_LIMITER.limit).mock.calls[0]?.[0].key;
    expect(key).toMatch(/^session:[0-9a-f]{64}$/);
    expect(key).not.toContain("secret-token");
  });

  it("answers 429 with Retry-After and the error shape without calling the API", async () => {
    const origin = vi.fn();
    vi.stubGlobal("fetch", origin);
    const response = await call(new Request("https://localhost:8443/api/me"), env(undefined, { API_LIMITER: limiter(false) }));
    expect(response.status).toBe(429);
    expect(response.headers.get("retry-after")).toBe("60");
    expect(await response.json()).toEqual({ error: { code: "rate_limited", message: "too many requests" } });
    expect(response.headers.get("x-frame-options")).toBe("DENY");
    expect(origin).not.toHaveBeenCalled();
  });

  it("never limits static assets", async () => {
    const bindings = env(undefined, { API_LIMITER: limiter(false), AUTH_LIMITER: limiter(false) });
    const response = await call(new Request("https://localhost:8443/today/"), bindings);
    expect(response.status).toBe(200);
  });
});

describe("module exports", () => {
  it("exports only functions, because workerd rejects any other named export", async () => {
    const module = await import("./index");
    for (const [name, value] of Object.entries(module)) {
      if (name === "default") continue;
      expect(typeof value, name).toBe("function");
    }
  });
});
