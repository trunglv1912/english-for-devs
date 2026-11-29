import { describe, expect, it } from "vitest";
import { rememberedReturn, rememberReturn, returnTarget, signInPath } from "@/platform/navigation";

describe("X12 return after an expired session", () => {
  it("remembers only known app routes, and a unit on Learn (B6)", () => {
    rememberReturn("/settings/");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/settings/");
    rememberReturn("/session/");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/session/");
    rememberReturn("/session/done/");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/today/");
    rememberReturn("/learn/tenses/");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/learn/tenses/");
    rememberReturn("/learn/tenses/", "?unit=A2-T-02");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/learn/tenses/?unit=A2-T-02");
    rememberReturn("/learn/tenses/", "?unit=https://example.com");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/learn/tenses/");
    rememberReturn("/settings/", "?unit=A2-T-02");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/settings/");
    sessionStorage.setItem("efd.returnTo", "/settings/?unit=A2-T-02");
    expect(rememberedReturn()).toBeNull();
    rememberReturn("/settings/");
    rememberReturn("/evil/?next=https://example.com");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/settings/");
  });

  it("returns to Learn › Phrases and Learn › Practice without their query", () => {
    rememberReturn("/learn/phrases/", "?mode=library&topic=Meetings");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/learn/phrases/");
    rememberReturn("/learn/practice/", "?set=A2");
    expect(returnTarget("/today/", rememberedReturn())).toBe("/learn/practice/");
    sessionStorage.setItem("efd.returnTo", "/learn/phrases/?mode=library");
    expect(rememberedReturn()).toBeNull();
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
