import { describe, expect, it } from "vitest";
import { rememberedReturn, rememberReturn, returnTarget, signInPath } from "@/platform/navigation";

describe("X12 return after an expired session", () => {
  it("remembers only known app routes", () => {
    rememberReturn("/settings/");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/settings/");
    rememberReturn("/session/");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/session/");
    rememberReturn("/session/done/");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/today/");
    rememberReturn("/learn/tenses/");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/learn/tenses/");
    rememberReturn("/learn/");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/learn/tenses/");
    rememberReturn("/settings/");
    rememberReturn("/evil/?next=https://example.com");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/settings/");
  });

  it("does not override onboarding or a pending deletion", () => {
    rememberReturn("/today/");
    expect(returnTarget("/onboarding/", rememberedReturn())).toBe("/onboarding/");
    expect(returnTarget("/settings/", rememberedReturn())).toBe("/settings/");
  });

  it("goes home when nothing was remembered", () => {
    expect(rememberedReturn()).toBeNull();
    expect(returnTarget("/today/", null)).toBe("/today/");
  });

  it("shows the plain sign-in to a visitor who never had a session here", () => {
    expect(signInPath()).toBe("/signin/");
    sessionStorage.setItem("efd.lastEmail", "minh.tran@example.com");
    expect(signInPath()).toBe("/signin/?expired=1");
  });
});
