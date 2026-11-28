import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import { apiMock, reply, route, settle } from "@/platform/apiMock";
import { renderWithClient } from "@/platform/testing";
import { PrivacySection } from "@/features/settings/PrivacySection";

vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

describe("S14 data and privacy", () => {
  it("sends one delete email however fast the button is pressed (AC-10.11)", async () => {
    route("POST", {
      "/api/me/deletion": async () => {
        await settle(20);
        return reply(null, 202);
      },
    });
    const say = vi.fn();
    renderWithClient(<PrivacySection keepOriginal={false} status={null} say={say} onKeepOriginal={vi.fn()} />);
    const send = screen.getByRole("button", { name: "Email me the link", hidden: true });
    fireEvent.click(send);
    fireEvent.click(send);
    await waitFor(() => expect(say).toHaveBeenCalled());
    expect(apiMock.POST).toHaveBeenCalledTimes(1);
  });

  it("describes both states of keep original text", () => {
    const off = renderWithClient(<PrivacySection keepOriginal={false} status={null} say={vi.fn()} onKeepOriginal={vi.fn()} />);
    expect(screen.getByText("Off: only the masked version is stored")).toBeTruthy();
    off.unmount();
    renderWithClient(<PrivacySection keepOriginal status={null} say={vi.fn()} onKeepOriginal={vi.fn()} />);
    expect(screen.getByText("On: the original text is stored with the masked version")).toBeTruthy();
  });
});
