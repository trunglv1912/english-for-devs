import { ApiError } from "@/platform/api/client";
import type { Me } from "@/platform/api/queries";

export type PageKind = "root" | "guest" | "onboarding" | "app";
export type SessionState =
  | { status: "pending" }
  | { status: "signedOut" }
  | { status: "error" }
  | { status: "signedIn"; onboarded: boolean; deletionPending: boolean };

export function sessionState(isLoading: boolean, error: unknown, me: Me | undefined): SessionState {
  if (isLoading) return { status: "pending" };
  if (error instanceof ApiError && error.status === 401) return { status: "signedOut" };
  if (error || !me) return { status: "error" };
  return { status: "signedIn", onboarded: me.onboarding.done, deletionPending: me.deletion !== null };
}

export function homeFor(onboarded: boolean, deletionPending: boolean): string {
  if (!onboarded) return "/onboarding/";
  return deletionPending ? "/settings/" : "/today/";
}

export function guardTarget(page: PageKind, state: SessionState): string | null {
  if (state.status === "pending" || state.status === "error") return null;
  if (state.status === "signedOut") return page === "guest" ? null : "/signin/";
  const home = homeFor(state.onboarded, state.deletionPending);
  if (page === "root" || page === "guest") return home;
  if (page === "onboarding") return state.onboarded ? home : null;
  return state.onboarded ? null : "/onboarding/";
}
