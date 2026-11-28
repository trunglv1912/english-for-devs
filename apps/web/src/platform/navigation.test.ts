import { describe, expect, it } from "vitest";
import { rememberReturn, returnTarget, signInPath } from "@/platform/navigation";

describe("X12 return after an expired session", () => {
  it("remembers only known app routes", () => {
    rememberReturn("/settings/");
    expect(returnTarget("/today/")).toBe("/settings/");
    rememberReturn("/evil/?next=https://example.com");
    expect(returnTarget("/today/")).toBe("/settings/");
  });

  it("does not override onboarding or a pending deletion", () => {
    rememberReturn("/today/");
    expect(returnTarget("/onboarding/")).toBe("/onboarding/");
    rememberReturn("/today/");
    expect(returnTarget("/settings/")).toBe("/settings/");
  });

  it("goes home when nothing was remembered", () => {
    expect(returnTarget("/today/")).toBe("/today/");
  });

  it("shows the plain sign-in to a visitor who never had a session here", () => {
    expect(signInPath()).toBe("/signin/");
    sessionStorage.setItem("efd.lastEmail", "minh.tran@example.com");
    expect(signInPath()).toBe("/signin/?expired=1");
  });
});
