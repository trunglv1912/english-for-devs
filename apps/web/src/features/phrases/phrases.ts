import type { LibraryWord, PhraseLibrary } from "@/platform/api/queries";
import { t, tPlural } from "@/platform/copy";

export type Mode = "review" | "library";

const MODES: readonly string[] = ["review", "library"] satisfies Mode[];

export function isMode(value: string | null): value is Mode {
  return value !== null && MODES.includes(value);
}

export function defaultMode(library: PhraseLibrary): Mode {
  return library.due > 0 ? "review" : "library";
}

export function phrasesHref(mode: Mode, topic: string | null): string {
  const params = new URLSearchParams({ mode });
  if (topic !== null) params.set("topic", topic);
  return `/learn/phrases/?${params.toString()}`;
}

export function isKnownTopic(library: PhraseLibrary, topic: string | null): boolean {
  return topic === null || library.topics.some((each) => each.name === topic);
}

export function dueIn(library: PhraseLibrary, topic: string | null): number {
  if (topic === null) return library.due;
  return library.topics.find((each) => each.name === topic)?.due ?? 0;
}

export function wordsIn(library: PhraseLibrary, topic: string | null): LibraryWord[] {
  return topic === null ? library.words : library.words.filter((word) => word.topic === topic);
}

export function stateLine(word: LibraryWord): string | null {
  if (word.state === "new") return t("phrases.word.state.new");
  if (word.state === "paused") return t("phrases.word.state.paused");
  if (word.state === "due") return t("phrases.word.state.due");
  const days = word.next_review_days;
  return days === null ? null : tPlural("phrases.word.state.next", days, { days });
}
