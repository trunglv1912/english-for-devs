import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { metadata as confirm } from "@/app/auth/confirm/page";
import { metadata as deleteAccount } from "@/app/account/delete/page";
import ErrorPage from "@/app/error";
import NotFound from "@/app/not-found";
import { metadata as onboarding } from "@/app/onboarding/page";
import { metadata as settings } from "@/app/settings/page";
import { metadata as signIn } from "@/app/signin/page";
import { metadata as today } from "@/app/today/page";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn(), push: vi.fn() }), useSearchParams: () => new URLSearchParams() }));

describe("route titles", () => {
  it("name each route with the product name", () => {
    const titles = [signIn, confirm, onboarding, today, settings, deleteAccount].map((page) => page.title);
    expect(titles).toEqual([
      "Sign in · Clearline",
      "Confirm sign-in · Clearline",
      "Get started · Clearline",
      "Today · Clearline",
      "Settings · Clearline",
      "Delete account · Clearline",
    ]);
  });
});

describe("fallback pages", () => {
  it("offers a way home from an unknown address", () => {
    render(<NotFound />);
    expect(screen.getByRole("heading", { name: "We can't find that page" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Go to Today" }).getAttribute("href")).toMatch(/^\/$/);
  });

  it("lets the user retry after an unexpected error", () => {
    const reset = vi.fn();
    render(<ErrorPage error={new Error("boom")} reset={reset} />);
    expect(screen.getByRole("heading", { name: "Something went wrong" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(reset).toHaveBeenCalledOnce();
    expect(screen.getByRole("link", { name: "Go to Today" })).toBeTruthy();
  });
});
