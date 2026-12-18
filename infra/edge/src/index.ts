import SECURITY_HEADERS from "./headers.json";

export interface Env {
  ASSETS: Fetcher;
  API_ORIGIN: string;
  ORIGIN_AUTH: string;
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
    const response = isApi ? await fetch(toOrigin(request, env), { redirect: "manual" }) : await env.ASSETS.fetch(request);
    return secured(response);
  },
} satisfies ExportedHandler<Env>;
