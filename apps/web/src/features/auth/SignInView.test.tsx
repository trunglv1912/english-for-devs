import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { renderWithClient } from "@/platform/testing";
import { SignInView } from "@/features/auth/SignInView";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn(), push: vi.fn() }) }));
vi.mock("@/platform/api/queries", () => ({
  useMe: () => ({ isPending: true, isFetching: true, isError: false }),
  useSaveTimezone: () => ({ mutate: vi.fn() }),
}));

function submit(email: string) {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: email } });
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
}

describe("S12 sign-in form", () => {
  it("asks for an email before sending", () => {
    renderWithClient(<SignInView expired={false} />);
    submit("");
    expect(screen.getByText("Enter your email.")).toBeTruthy();
    expect(screen.getByLabelText("Email").getAttribute("aria-invalid")).toBe("true");
  });

  it("rejects an address that is not an email", () => {
    renderWithClient(<SignInView expired={false} />);
    submit("minh.tran");
    expect(screen.getByText("Enter an email like minh.tran@example.com.")).toBeTruthy();
  });

  it("offers the typo fix before sending (A5)", () => {
    renderWithClient(<SignInView expired={false} />);
    submit("minh.tran@gmial.com");
    expect(screen.getByText("Did you mean gmail.com?")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Use minh.tran@gmail.com" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Keep it" })).toBeTruthy();
  });

  it("shows the session-expired variant with the email prefilled (X12)", () => {
    sessionStorage.setItem("efd.lastEmail", "minh.tran@example.com");
    renderWithClient(<SignInView expired />);
    expect(screen.getByRole("heading", { name: "Sign in to keep going" })).toBeTruthy();
    expect(screen.getByLabelText("Email")).toHaveProperty("value", "minh.tran@example.com");
    expect(screen.getByRole("button", { name: "Send sign-in link" })).toBeTruthy();
  });

  it("keeps the normal copy when no session was seen in this tab (X12)", () => {
    renderWithClient(<SignInView expired />);
    expect(screen.getByRole("heading", { name: "Sound natural at work." })).toBeTruthy();
  });

  it("prefills a known email after a scheduled deletion", () => {
    sessionStorage.setItem("efd.lastEmail", "minh.tran@example.com");
    renderWithClient(<SignInView expired={false} />);
    expect(screen.getByRole("heading", { name: "Sound natural at work." })).toBeTruthy();
    expect(screen.getByLabelText("Email")).toHaveProperty("value", "minh.tran@example.com");
  });
});
