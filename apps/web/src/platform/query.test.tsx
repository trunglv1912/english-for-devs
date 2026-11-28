import { focusManager } from "@tanstack/react-query";
import { act, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import { apiMock, failure, reply, route } from "@/platform/apiMock";
import { useMe } from "@/platform/api/queries";
import { QueryProvider } from "@/platform/query";
import { meFixture } from "@/platform/testing";

vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

function Email() {
  const me = useMe();
  return <p>{me.data?.email ?? "none"}</p>;
}

function restoredFromCache(): Event {
  const event = new Event("pageshow");
  Object.defineProperty(event, "persisted", { value: true });
  return event;
}

describe("AC-10.10 a signed-out page does not come back", () => {
  it("checks the session again when the browser restores the page from its cache", async () => {
    route("GET", { "/api/me": () => (apiMock.GET.mock.calls.length > 1 ? failure(401) : reply(meFixture())) });
    render(
      <QueryProvider>
        <Email />
      </QueryProvider>,
    );
    await screen.findByText("minh.tran@example.com");
    act(() => {
      window.dispatchEvent(restoredFromCache());
    });
    await waitFor(() => expect(screen.queryByText("minh.tran@example.com")).toBeNull());
    await waitFor(() => expect(apiMock.GET).toHaveBeenCalledTimes(2));
  });

  it("checks the session again when the window regains focus (A11)", async () => {
    route("GET", { "/api/me": () => reply(meFixture()) });
    render(
      <QueryProvider>
        <Email />
      </QueryProvider>,
    );
    await screen.findByText("minh.tran@example.com");
    act(() => {
      focusManager.setFocused(false);
      focusManager.setFocused(true);
    });
    await waitFor(() => expect(apiMock.GET).toHaveBeenCalledTimes(2));
    focusManager.setFocused(undefined);
  });
});
