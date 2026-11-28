import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import { failure, reply, route } from "@/platform/apiMock";
import { renderWithClient } from "@/platform/testing";
import { ConfirmView } from "@/features/auth/ConfirmView";

const navigation = vi.hoisted(() => ({ replace: vi.fn(), push: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => navigation }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

describe("S12 confirm", () => {
  it("hands over to the root gate once the link is used, even if loading the account fails", async () => {
    route("POST", {
      "/api/auth/confirm/preview": () => reply({ email: "minh.tran@example.com", state: "valid" }),
      "/api/auth/confirm": () => reply({ next: "today" }),
    });
    route("GET", { "/api/me": () => failure(500) });
    renderWithClient(<ConfirmView token="abc" />);
    fireEvent.click(await screen.findByRole("button", { name: "Continue" }));
    await waitFor(() => expect(navigation.replace).toHaveBeenCalledWith("/"));
    expect(screen.queryByText("We couldn't sign you in. Try again in a minute.")).toBeNull();
    expect(screen.queryByRole("heading", { name: "This link has expired" })).toBeNull();
  });
});
