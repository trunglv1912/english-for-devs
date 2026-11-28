import { act, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderWithClient } from "@/platform/testing";
import { RESEND_AFTER_SECONDS, SentView } from "@/features/auth/SentView";

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("A6 resend timer", () => {
  it("enables Resend only after 30 seconds", () => {
    renderWithClient(<SentView email="minh.tran@example.com" />);
    const resend = screen.getByRole("button", { name: /resend/ });
    expect(resend).toHaveProperty("disabled", true);
    expect(resend.textContent).toBe("resend in 30 s");

    act(() => {
      vi.advanceTimersByTime((RESEND_AFTER_SECONDS - 1) * 1000);
    });
    expect(screen.getByRole("button", { name: /resend/ })).toHaveProperty("disabled", true);

    act(() => {
      vi.advanceTimersByTime(1000);
    });
    const ready = screen.getByRole("button", { name: "resend" });
    expect(ready).toHaveProperty("disabled", false);
  });

  it("moves focus to the heading when it replaces the form", () => {
    renderWithClient(<SentView email="minh.tran@example.com" />);
    expect(document.activeElement).toBe(screen.getByRole("heading", { name: "Check your inbox" }));
  });

  it("shows where the link went without asking for this device (A2)", () => {
    renderWithClient(<SentView email="minh.tran@example.com" />);
    expect(screen.getByRole("heading", { name: "Check your inbox" })).toBeTruthy();
    expect(screen.getByText("minh.tran@example.com").tagName).toBe("STRONG");
    expect(document.body.textContent).not.toContain("this device");
  });
});
