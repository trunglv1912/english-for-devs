import { waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import { reply, route, settle } from "@/platform/apiMock";
import { meFixture, renderWithClient } from "@/platform/testing";
import { SessionGate } from "@/features/session/SessionGate";

const replace = vi.fn();
const router = { replace, push: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

describe("X12 the root gate returns to the remembered screen", () => {
  it("goes only to the remembered route, even after it is forgotten", async () => {
    sessionStorage.setItem("efd.returnTo", "/settings/");
    const me = meFixture({ onboarding: { step: 3, done: true } });
    route("GET", { "/api/me": () => reply(me) });
    route("PATCH", { "/api/me/settings": (_path, init) => reply({ ...me.settings, ...(init?.body as object) }) });
    renderWithClient(<SessionGate page="root">{() => null}</SessionGate>);
    await waitFor(() => expect(replace).toHaveBeenCalled());
    await settle(20);
    expect(replace.mock.calls).toEqual([["/settings/"]]);
    expect(sessionStorage.getItem("efd.returnTo")).toBeNull();
  });
});
