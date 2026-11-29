import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Lesson } from "@/components/Lesson/Lesson";
import { StepBar } from "@/components/StepBar/StepBar";
import { lessonFixture, pathFixture, tenseUnitFixture } from "@/platform/testing";
import { firstView, kicker, needsAnotherWay, pickUnit, stepBar, unlockLine, workedExamples } from "@/features/tenses/tenses";

describe("S05 Lesson", () => {
  it("shows the key rule, the first mistake, the pattern, the gloss and the pairs (AC-05.1, L10)", () => {
    render(<Lesson lesson={lessonFixture()} title="Past Simple" showGloss />);
    const lesson = screen.getByRole("article", { name: "Lesson: Past Simple" });
    expect(within(lesson).getByText("Use the past simple for finished actions at a stated past time.")).toBeTruthy();
    expect(lesson.querySelector("del")?.textContent).toBe("I fix the bug yesterday.");
    expect(lesson.querySelector("ins")?.textContent).toBe("I fixed the bug yesterday.");
    expect(within(lesson).getAllByRole("listitem").map((item) => item.textContent)).toEqual(["verb-ed / irregular past", "didn't + verb"]);
    expect([...lesson.querySelectorAll('[lang="vi"]')].map((node) => node.textContent)).toEqual([
      "Có yesterday → dùng quá khứ.",
      "Dùng cho việc đã xong tại thời điểm xác định.",
    ]);
    expect(within(lesson).getByText("Same news, two audiences")).toBeTruthy();
    expect(within(lesson).getByText("We fixed the issue and deployed the update.")).toBeTruthy();
  });

  it("drops the gloss for English-only learners and the pairs when compact or empty (AC-10.6)", () => {
    const { rerender } = render(<Lesson lesson={lessonFixture()} title="Past Simple" showGloss={false} compact />);
    expect(screen.queryByText("Dùng cho việc đã xong tại thời điểm xác định.")).toBeNull();
    expect(screen.queryByText("Same news, two audiences")).toBeNull();
    rerender(<Lesson lesson={lessonFixture({ pairs: [], mistakes: [] })} title="Past Simple" showGloss />);
    expect(screen.queryByText("Same news, two audiences")).toBeNull();
    expect(screen.queryByText("Watch out")).toBeNull();
  });
});

describe("S05 StepBar", () => {
  const unit = tenseUnitFixture({
    step: 3,
    steps: [
      { n: 1, key: "concept", done: true },
      { n: 2, key: "examples", done: true },
      { n: 3, key: "practice", done: false },
      { n: 4, key: "use", done: false },
    ],
  });

  it("marks the current step, names done steps and only offers open steps", () => {
    const onSelect = vi.fn();
    render(<StepBar label="Unit steps" doneLabel=", done" steps={stepBar(unit)} current={3} onSelect={onSelect} />);
    const list = screen.getByRole("list", { name: "Unit steps" });
    const items = within(list).getAllByRole("listitem");
    expect(items.map((item) => item.textContent)).toEqual(["1 Concept, done", "2 Dev examples, done", "3 Guided practice", "4 Use it for real"]);
    expect(items[2]?.getAttribute("aria-current")).toBe("step");
    expect(within(list).getAllByRole("button").map((button) => button.textContent)).toEqual(["1 Concept, done", "2 Dev examples, done"]);
    fireEvent.click(within(list).getByRole("button", { name: "2 Dev examples, done" }));
    expect(onSelect).toHaveBeenCalledWith(2);
    expect(within(list).getAllByRole("button").map((button) => button.getAttribute("aria-label"))).toEqual(["1 Concept, done", "2 Dev examples, done"]);
    expect(items[2]?.querySelector("[data-short]")?.getAttribute("data-short")).toBe("3 Practice");
  });

  it("is read-only without a handler", () => {
    render(<StepBar label="Unit steps" doneLabel=", done" steps={stepBar(unit)} current={3} />);
    expect(screen.queryAllByRole("button")).toHaveLength(0);
  });
});

describe("tense helpers", () => {
  it("picks the asked unit unless it is locked, else the current one (AC-05.2)", () => {
    const path = pathFixture();
    expect(pickUnit(path, "A2-T-02")).toBe("A2-T-01");
    expect(pickUnit(pathFixture({ units: path.units.map((unit) => (unit.number === 2 ? { ...unit, state: "open" } : unit)) }), "A2-T-02")).toBe("A2-T-02");
    expect(pickUnit(path, null)).toBe("A2-T-01");
    expect(pickUnit(pathFixture({ current: null }), null)).toBe("A2-T-03");
    expect(pickUnit(pathFixture({ current: null, units: [] }), null)).toBeNull();
  });

  it("starts at the unit's step, or the done view for a done unit (AC-05.3)", () => {
    expect(firstView(tenseUnitFixture({ step: 2 }))).toBe(2);
    expect(firstView(tenseUnitFixture({ state: "done", step: null }))).toBe("done");
    expect(kicker(tenseUnitFixture(), 2)).toBe("Unit 1 · A2 · step 2 of 4");
    expect(kicker(tenseUnitFixture(), "done")).toBe("Unit 1 · A2 · done");
  });

  it("names the unlock rule before a pass and the missing real use after it (AC-05.2, L4)", () => {
    expect(unlockLine(tenseUnitFixture())).toBe("Unit 2 opens when you score 80% or more in practice.");
    expect(unlockLine(tenseUnitFixture({ practice: { count: 3, passed: true, fails: 0, best: { right: 3, total: 3 }, run: null } }))).toBe(
      "Practice passed. Real use: not yet. Try it in a real message.",
    );
    expect(unlockLine(tenseUnitFixture({ unlock: { practice_ok: false, real_use_ok: false, next: null } }))).toBe("This is the last unit.");
  });

  it("shows the rule another way after three failed runs without a pass (L5)", () => {
    const practice = { count: 3, passed: false, fails: 3, best: { right: 1, total: 3 }, run: null };
    expect(needsAnotherWay(tenseUnitFixture({ practice }))).toBe(true);
    expect(needsAnotherWay(tenseUnitFixture({ practice: { ...practice, fails: 2 } }))).toBe(false);
    expect(needsAnotherWay(tenseUnitFixture({ practice: { ...practice, passed: true } }))).toBe(false);
    expect(workedExamples(tenseUnitFixture())).toEqual(["I fixed the bug yesterday.", "I didn't fix it."]);
  });
});
