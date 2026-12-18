import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, call, withTimeout } from "@/platform/api/client";

function hangingFetch(_: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  return new Promise((_resolve, reject) => {
    init?.signal?.addEventListener("abort", () => reject(init.signal?.reason));
  });
}

describe("withTimeout", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("aborts a request that takes longer than the timeout", async () => {
    vi.stubGlobal("fetch", vi.fn(hangingFetch));

    await expect(withTimeout(new Request("https://app.example.com/api/health"), 10)).rejects.toThrow();
  });

  it("turns a timeout into a network error", async () => {
    vi.stubGlobal("fetch", vi.fn(hangingFetch));
    const request = withTimeout(new Request("https://app.example.com/api/health"), 10).then((response) => ({ response }));

    await expect(call(request)).rejects.toEqual(new ApiError(0, "network_error"));
  });
});
