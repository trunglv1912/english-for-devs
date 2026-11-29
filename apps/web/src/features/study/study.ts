import type { StudySession, Today } from "@/platform/api/queries";
import type { CopyKey } from "@/platform/copy";

export type TodayState = "active" | "done" | "empty" | "ready";

const STEP_NAMES: Record<string, CopyKey> = { warm_up: "phrases.review.progress" };

export function isWarmUp(kind: string): boolean {
  return kind === "warm_up";
}

export function stepName(kind: string): CopyKey {
  return STEP_NAMES[kind] ?? "today.step.next";
}

export function todayState(today: Today): TodayState {
  if (today.active) return "active";
  if (today.finished) return "done";
  return today.plan.steps.some((step) => isWarmUp(step.kind)) ? "ready" : "empty";
}

export function currentStep(session: StudySession) {
  return session.steps.find((step) => step.position === session.current) ?? null;
}

export function sessionTarget(today: Today | undefined, finished: boolean): string | null {
  if (finished) return "/session/done/";
  if (!today) return null;
  const step = today.active && currentStep(today.active);
  return step && isWarmUp(step.kind) ? null : "/today/";
}

export function reviewedCount(session: StudySession): number {
  return session.summary?.total ?? session.steps.reduce((sum, step) => sum + step.done, 0);
}
