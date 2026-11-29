import { ApiError } from "@/platform/api/client";
import type { PracticeAnswer, PracticeItem } from "@/platform/api/queries";
import type { CopyKey } from "@/platform/copy";

const GAP = /___(\s*\([^)]*\))?/;

export type Attempt = { item: string; id: string };

export function gapParts(prompt: string): [string, string] | null {
  const match = GAP.exec(prompt);
  if (!match) return null;
  return [prompt.slice(0, match.index), prompt.slice(match.index + match[0].length)];
}

export function hintOf(prompt: string): string {
  return GAP.exec(prompt)?.[1]?.trim() ?? "";
}

export function fillGap(prompt: string, text: string): string {
  return prompt.replace(GAP, text);
}

export function correctOption(item: PracticeItem, sentence: string): string | null {
  return item.options.find((option) => fillGap(item.prompt, option) === sentence || option === sentence) ?? null;
}

export const isConflict = (error: unknown) => error instanceof ApiError && error.status === 409;
export const mayHaveSaved = (error: unknown) => error instanceof ApiError && (error.status === 0 || error.status >= 500);

export function attemptFor(previous: Attempt | null, itemId: string, lastError: unknown, newId: () => string): Attempt {
  return previous?.item === itemId && mayHaveSaved(lastError) ? previous : { item: itemId, id: newId() };
}

const HEADS: Record<PracticeAnswer["outcome"], CopyKey> = {
  right: "practice.feedback.right",
  also: "practice.feedback.also",
  wrong: "practice.feedback.wrong",
  check: "practice.feedback.compare",
};

export function feedbackHead(outcome: PracticeAnswer["outcome"]): CopyKey {
  return HEADS[outcome];
}

export function isRight(outcome: PracticeAnswer["outcome"]): boolean {
  return outcome === "right" || outcome === "also";
}
