import type { PracticeRun, PracticeSet, PracticeSets } from "@/platform/api/queries";
import { t, tPlural } from "@/platform/copy";

type Named = { set_kind?: PracticeSet["kind"]; kind?: string; level: string | null };

export function setName({ set_kind, kind, level }: Named): string {
  const missed = (set_kind ?? kind) === "missed";
  return missed || !level ? t("practice.missed.title") : t("practice.set.level", { level });
}

export function skillsLine(set: PracticeSet): string {
  return set.skills.map((skill) => t(`practice.skill.${skill}`)).join(" · ");
}

export function setCount(set: PracticeSet): string {
  return set.run ? t("practice.set.resume", { position: set.run.position, total: set.run.total }) : tPlural("practice.set.count", set.questions, { count: set.questions });
}

export function allSets(sets: PracticeSets): PracticeSet[] {
  return [sets.missed, ...sets.sets];
}

export function defaultSet(sets: PracticeSets): PracticeSet | null {
  if (sets.missed.questions > 0) return sets.missed;
  return sets.sets.find((set) => set.run) ?? sets.sets[0] ?? null;
}

export function findSet(sets: PracticeSets, id: string | null): PracticeSet | null {
  return allSets(sets).find((set) => set.id === id) ?? null;
}

export function startLabel(set: PracticeSet): string {
  if (set.run) return t("practice.start.resume", { set: setName(set) });
  if (set.kind === "missed") return tPlural("practice.start.missed", set.questions, { count: set.questions });
  return t("practice.start.set", { level: set.level ?? "" });
}

export function setHref(id: string): string {
  return `/learn/practice/?set=${encodeURIComponent(id)}`;
}

export function cameBackIn(run: PracticeRun): number {
  return run.kind === "set" ? Math.max(run.done - run.right, 0) : 0;
}
