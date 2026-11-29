import { describe, expect, it } from "vitest";
import { libraryFixture, libraryWordFixture, newWord, pausedWord } from "@/platform/testing";
import { defaultMode, dueIn, isKnownTopic, isMode, phrasesHref, stateLine, wordsIn } from "@/features/phrases/phrases";

describe("phrases helpers", () => {
  it("accepts only the two modes from the address", () => {
    expect([isMode("review"), isMode("library"), isMode("pairs"), isMode(null)]).toEqual([true, true, false, false]);
  });

  it("opens in Review only when something is due", () => {
    expect(defaultMode(libraryFixture())).toBe("review");
    expect(defaultMode(libraryFixture({ due: 0 }))).toBe("library");
  });

  it("builds the address with an optional topic", () => {
    expect(phrasesHref("library", null)).toBe("/learn/phrases/?mode=library");
    expect(phrasesHref("review", "Bugs and testing")).toBe("/learn/phrases/?mode=review&topic=Bugs+and+testing");
  });

  it("counts due words and filters words by topic", () => {
    const library = libraryFixture();
    expect([dueIn(library, null), dueIn(library, "Meetings"), dueIn(library, "Unknown")]).toEqual([1, 0, 0]);
    expect(wordsIn(library, "Meetings").map((word) => word.term)).toEqual(["agenda"]);
    expect([isKnownTopic(library, null), isKnownTopic(library, "Meetings"), isKnownTopic(library, "Unknown")]).toEqual([true, true, false]);
  });

  it("words the state line of each word", () => {
    expect(stateLine(newWord)).toBe("Not started");
    expect(stateLine(pausedWord)).toBe("Paused");
    expect(stateLine(libraryWordFixture())).toBe("Due today");
    expect(stateLine(libraryWordFixture({ state: "learning", next_review_days: 1 }))).toBe("Next review in 1 day");
    expect(stateLine(libraryWordFixture({ state: "learning", next_review_days: null, strength: null }))).toBeNull();
  });
});
