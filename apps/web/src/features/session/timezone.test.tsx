import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import { apiMock, reply, route, settle } from "@/platform/apiMock";
import { meFixture, renderWithClient } from "@/platform/testing";
import { SessionGate } from "@/features/session/SessionGate";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn(), push: vi.fn() }) }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

function onDevice(timeZone: string) {
  const Real = Intl.DateTimeFormat;
  vi.spyOn(Intl, "DateTimeFormat").mockImplementation(function (locales?: string | string[], options?: Intl.DateTimeFormatOptions) {
    return new Real(locales, options ?? { timeZone });
  } as typeof Intl.DateTimeFormat);
}

function signedIn() {
  const me = meFixture({ onboarding: { step: 3, done: true } });
  route("GET", { "/api/me": () => reply(me) });
  route("PATCH", { "/api/me/settings": (_path, init) => reply({ ...me.settings, ...(init?.body as object) }) });
  renderWithClient(<SessionGate page="app">{(current) => <p>{current.settings.timezone}</p>}</SessionGate>);
}

describe("the device time zone reaches the account once", () => {
  it("sends the zone silently when it differs from the saved one", async () => {
    onDevice("Europe/Berlin");
    signedIn();
    await waitFor(() => expect(apiMock.PATCH).toHaveBeenCalledWith("/api/me/settings", { body: { timezone: "Europe/Berlin" } }));
    expect(await screen.findByText("Europe/Berlin")).toBeTruthy();
    await settle(20);
    expect(apiMock.PATCH).toHaveBeenCalledTimes(1);
  });

  it("sends nothing when the zones match", async () => {
    onDevice("Asia/Ho_Chi_Minh");
    signedIn();
    await screen.findByText("Asia/Ho_Chi_Minh");
    await settle(20);
    expect(apiMock.PATCH).not.toHaveBeenCalled();
  });

  it("sends nothing when the browser names the saved zone by another alias", async () => {
    onDevice("Asia/Saigon");
    signedIn();
    await screen.findByText("Asia/Ho_Chi_Minh");
    await settle(20);
    expect(apiMock.PATCH).not.toHaveBeenCalled();
  });
});
