import type { PlanStep, StudySession, StudyStep, Today } from "@/platform/api/queries";
import type { CopyKey } from "@/platform/copy";

export type TodayState = "active" | "done" | "empty" | "ready";
export type TensePlanStep = Extract<PlanStep, { kind: "tense" }>;
export type TenseStudyStep = Extract<StudyStep, { kind: "tense" }>;
export type PracticeStudyStep = Extract<StudyStep, { kind: "practice" }>;

const STEP_NAMES: Record<string, CopyKey> = { warm_up: "phrases.review.progress", tense: "tenses.unit.progress", practice: "practice.title" };
const NEXT_LABELS: Record<string, CopyKey> = { tense: "today.bar.next.tense", practice: "today.bar.next.practice" };

export function isKnownStep(kind: string): boolean {
  return Object.hasOwn(STEP_NAMES, kind);
}

export function stepName(kind: string): CopyKey {
  return STEP_NAMES[kind] ?? "today.step.next";
}

export function knownSteps(today: Today): PlanStep[] {
  return today.plan.steps.filter((step) => isKnownStep(step.kind));
}

export function tensePlanStep(today: Today): TensePlanStep | null {
  return today.plan.steps.find((step): step is TensePlanStep => step.kind === "tense") ?? null;
}

export function todayState(today: Today): TodayState {
  if (today.active) return "active";
  if (today.finished) return "done";
  return knownSteps(today).length > 0 ? "ready" : "empty";
}

export function currentStep(session: StudySession): StudyStep | null {
  return session.steps.find((step) => step.position === session.current) ?? null;
}

export function finishLabel(session: StudySession, step: StudyStep | null): CopyKey {
  const next = step && session.steps.find((other) => other.position === step.position + 1);
  return (next && NEXT_LABELS[next.kind]) ?? "today.bar.finish";
}

export function sessionTarget(today: Today | undefined, finished: boolean): string | null {
  if (finished) return "/session/done/";
  if (!today) return null;
  const step = today.active && currentStep(today.active);
  return step && isKnownStep(step.kind) ? null : "/today/";
}

export function reviewedCount(session: StudySession): number {
  return session.summary?.total ?? session.steps.reduce((sum, step) => sum + (step.kind === "warm_up" ? step.done : 0), 0);
}
