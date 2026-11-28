import { describe, expect, it } from "vitest";
import { ApiError } from "@/platform/api/client";
import { meFixture } from "@/platform/testing";
import { guardTarget, sessionState, type SessionState } from "@/features/session/guard";

const signedIn = (onboarded: boolean, deletionPending = false): SessionState => ({ status: "signedIn", onboarded, deletionPending });

describe("session state", () => {
  it("reads a 401 as signed out", () => {
    expect(sessionState(false, new ApiError(401, "not_authenticated"), undefined)).toEqual({ status: "signedOut" });
  });

  it("reads other failures as an error, not a sign-out", () => {
    expect(sessionState(false, new ApiError(0, "network_error"), undefined)).toEqual({ status: "error" });
  });

  it("reads onboarding and deletion from me", () => {
    const me = meFixture({ onboarding: { step: 3, done: true }, deletion: { requested_at: "2026-11-01T00:00:00Z", due_at: "2026-12-01T00:00:00Z" } });
    expect(sessionState(false, null, me)).toEqual(signedIn(true, true));
  });
});

describe("guards", () => {
  it("waits while the session loads", () => {
    expect(guardTarget("app", { status: "pending" })).toBeNull();
  });

  it("sends signed-out users to Sign in, except on Sign in", () => {
    expect(guardTarget("app", { status: "signedOut" })).toBe("/signin/");
    expect(guardTarget("onboarding", { status: "signedOut" })).toBe("/signin/");
    expect(guardTarget("guest", { status: "signedOut" })).toBeNull();
  });

  it("moves signed-in users away from Sign in (AC-10.8)", () => {
    expect(guardTarget("guest", signedIn(false))).toBe("/onboarding/");
    expect(guardTarget("guest", signedIn(true))).toBe("/today/");
  });

  it("routes the root by session", () => {
    expect(guardTarget("root", signedIn(true))).toBe("/today/");
    expect(guardTarget("root", signedIn(false))).toBe("/onboarding/");
  });

  it("keeps an un-onboarded user in onboarding", () => {
    expect(guardTarget("app", signedIn(false))).toBe("/onboarding/");
    expect(guardTarget("onboarding", signedIn(false))).toBeNull();
    expect(guardTarget("onboarding", signedIn(true))).toBe("/today/");
  });

  it("lands a user with a pending deletion on Settings", () => {
    expect(guardTarget("root", signedIn(true, true))).toBe("/settings/");
    expect(guardTarget("app", signedIn(true, true))).toBeNull();
  });
});
