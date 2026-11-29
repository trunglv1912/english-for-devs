import type { PracticeAnswer, PracticeItem } from "@/platform/api/queries";
import type { CopyKey } from "@/platform/copy";

const GAP = /___(?: \([^)]*\))?/;

export function gapParts(prompt: string): [string, string] | null {
  const match = GAP.exec(prompt);
  if (!match) return null;
  return [prompt.slice(0, match.index), prompt.slice(match.index + match[0].length)];
}

export function hintOf(prompt: string): string {
  return GAP.exec(prompt)?.[0].slice(3).trim() ?? "";
}

export function fillGap(prompt: string, text: string): string {
  return prompt.replace(GAP, text);
}

export function gapAnswer(prompt: string, sentence: string): string | null {
  const parts = gapParts(prompt);
  if (!parts) return null;
  const [before, after] = parts;
  const fits = sentence.length >= before.length + after.length && sentence.startsWith(before) && sentence.endsWith(after);
  return fits ? sentence.slice(before.length, sentence.length - after.length) : null;
}

export function correctOption(item: PracticeItem, sentence: string): string | null {
  return item.options.find((option) => fillGap(item.prompt, option) === sentence || option === sentence) ?? null;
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
