import type { TensePath, TenseUnit } from "@/platform/api/queries";
import { t, type CopyKey } from "@/platform/copy";
import type { Step } from "@/components/StepBar/StepBar";

export type StepKey = TenseUnit["steps"][number]["key"];
export type StepNumber = TenseUnit["steps"][number]["n"];
export type View = StepNumber | "done";

const STEP_NAMES: Record<StepKey, CopyKey> = {
  concept: "tenses.unit.step.concept",
  examples: "tenses.unit.step.examples",
  practice: "tenses.unit.step.practice",
  use: "tenses.unit.step.use",
};

export function stepName(key: StepKey): string {
  return t(STEP_NAMES[key]);
}

export function pickUnit(path: TensePath, wanted: string | null): string | null {
  const asked = path.units.find((unit) => unit.id === wanted && unit.state !== "locked");
  return asked?.id ?? path.current ?? path.units.at(-1)?.id ?? null;
}

export function firstView(unit: TenseUnit): View {
  return unit.state === "done" ? "done" : (unit.step ?? 1);
}

export function stepBar(unit: TenseUnit): Step[] {
  const reached = unit.step ?? 4;
  return unit.steps.map((step) => ({
    n: step.n,
    label: t("tenses.unit.stepLabel", { n: step.n, name: stepName(step.key) }),
    short: step.key === "practice" ? t("tenses.unit.stepLabel", { n: step.n, name: t("tenses.unit.step.practiceShort") }) : undefined,
    done: step.done,
    open: step.done || step.n <= reached,
  }));
}

export function kicker(unit: TenseUnit, view: View): string {
  if (view === "done" || unit.state === "done") return t("tenses.unit.kickerDone", { number: unit.number, level: unit.level });
  return t("tenses.unit.kicker", { number: unit.number, level: unit.level, step: view });
}

export function unlockLine(unit: TenseUnit): string {
  if (unit.practice.passed) return t("tenses.unlock.missing");
  return unit.unlock.next ? t("tenses.unlock.rule", { number: unit.number + 1 }) : t("tenses.unlock.last");
}

export function needsAnotherWay(unit: TenseUnit): boolean {
  return unit.practice.fails >= 3 && !unit.practice.passed;
}

export function workedExamples(unit: TenseUnit): string[] {
  return unit.lesson.mistakes.slice(0, 2).map((mistake) => mistake.right);
}
