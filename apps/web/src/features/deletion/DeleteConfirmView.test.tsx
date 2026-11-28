import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import { apiMock, failure, offline, reply, route } from "@/platform/apiMock";
import { renderWithClient } from "@/platform/testing";
import { ConfirmView } from "@/features/auth/ConfirmView";
import { DeleteConfirmView } from "@/features/deletion/DeleteConfirmView";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn(), push: vi.fn() }) }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

const views = [
  { name: "sign-in confirm", path: "/api/auth/confirm/preview", render: () => renderWithClient(<ConfirmView token="abc" />) },
  { name: "delete confirm", path: "/api/me/deletion/confirm/preview", render: () => renderWithClient(<DeleteConfirmView token="abc" />) },
];

describe.each(views)("$name link preview", ({ path, render }) => {
  it("offers a retry and a way back when the check fails", async () => {
    route("POST", { [path]: offline });
    render();
    const retry = await screen.findByRole("button", { name: "Try again" });
    expect(screen.getByRole("link", { name: "Back to sign in" }).getAttribute("href")).toMatch(/^\/signin\/?$/);
    route("POST", { [path]: () => reply({ email: "minh.tran@example.com", state: "valid" }) });
    fireEvent.click(retry);
    expect(await screen.findByText(/minh\.tran@example\.com/)).toBeTruthy();
    expect(apiMock.POST).toHaveBeenCalledTimes(2);
  });

  it("treats an unreadable token as a dead link", async () => {
    route("POST", { [path]: () => failure(422) });
    render();
    expect(await screen.findByRole("heading", { name: "This link has expired" })).toBeTruthy();
  });
});

describe("AC-10.11 deletion scheduled", () => {
  it("lets Sign in prefill the account's email", async () => {
    route("POST", {
      "/api/me/deletion/confirm/preview": () => reply({ email: "minh.tran@example.com", state: "valid" }),
      "/api/me/deletion/confirm": () => reply({ requested_at: "2026-11-28T00:00:00Z", due_at: "2026-12-28T00:00:00Z" }),
    });
    renderWithClient(<DeleteConfirmView token="abc" />);
    fireEvent.click(await screen.findByRole("button", { name: "Delete account" }));
    expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
    expect(sessionStorage.getItem("efd.lastEmail")).toBe("minh.tran@example.com");
  });
});
