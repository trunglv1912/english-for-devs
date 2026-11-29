import { describe, expect, it } from "vitest";
import { practiceSetFixture, practiceSetsFixture } from "@/platform/testing";
import { defaultSet, setCount, setHref, setName, skillsLine, startLabel } from "@/features/practice/sets";

const run = { id: "00000000-0000-4000-8000-0000000000e1", position: 3, total: 10 };

describe("practice sets", () => {
  it("names the missed set and level sets, for sets and for session steps", () => {
    expect(setName(practiceSetsFixture().missed)).toBe("Missed in practice");
    expect(setName(practiceSetFixture({ level: "B1" }))).toBe("B1 set");
    expect(setName({ set_kind: "level", level: "C1" })).toBe("C1 set");
    expect(setName({ set_kind: "missed", level: null })).toBe("Missed in practice");
  });

  it("lists skills and the real count, or where to resume", () => {
    expect(skillsLine(practiceSetFixture())).toBe("Tenses · Patterns");
    expect(setCount(practiceSetFixture({ questions: 7 }))).toBe("7 Qs");
    expect(setCount(practiceSetFixture({ questions: 1 }))).toBe("1 Q");
    expect(setCount(practiceSetFixture({ run }))).toBe("Resume · 3 / 10");
  });

  it("picks the missed set first, then a set in progress, then the first set (AC-11.2)", () => {
    const sets = practiceSetsFixture();
    expect(defaultSet(sets)?.id).toBe("missed");
    const noMisses = { ...sets, missed: { ...sets.missed, questions: 0 } };
    expect(defaultSet(noMisses)?.id).toBe("A1");
    expect(defaultSet({ ...noMisses, sets: [practiceSetFixture({ id: "A1", level: "A1" }), practiceSetFixture({ run })] })?.id).toBe("A2");
    expect(defaultSet({ ...noMisses, sets: [] })).toBeNull();
  });

  it("words the start action and links by set id", () => {
    expect(startLabel(practiceSetsFixture().missed)).toBe("Start · 3 from your misses");
    expect(startLabel(practiceSetFixture({ level: "B2" }))).toBe("Start · B2 set");
    expect(setHref("missed")).toBe("/learn/practice/?set=missed");
  });
});
