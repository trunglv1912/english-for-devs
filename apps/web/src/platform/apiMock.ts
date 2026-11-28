import { vi } from "vitest";

type Reply = { data?: unknown; error?: unknown; response: Response };
type Handler = (path: string, init?: { body?: unknown }) => Promise<Reply>;

export const apiMock = { GET: vi.fn<Handler>(), POST: vi.fn<Handler>(), PATCH: vi.fn<Handler>(), DELETE: vi.fn<Handler>() };

export function reply(data: unknown, status = 200): Promise<Reply> {
  return Promise.resolve({ data, response: new Response(null, { status }) });
}

export function failure(status: number, error: unknown = {}): Promise<Reply> {
  return Promise.resolve({ error, response: new Response(null, { status }) });
}

export function offline(): Promise<Reply> {
  return Promise.reject(new TypeError("Failed to fetch"));
}

export function route(method: keyof typeof apiMock, table: Record<string, Handler>): void {
  apiMock[method].mockImplementation((path, init) => table[path]?.(path, init) ?? failure(404));
}

export function settle(ms = 0): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
