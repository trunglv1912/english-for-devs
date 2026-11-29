import { describe, expect, it } from "vitest";
import type { StudySession, Today } from "@/platform/api/queries";
import { sessionFixture, todayFixture } from "@/platform/testing";
import { sessionTarget, stepName, todayState } from "@/features/study/study";

const tenseStep = { position: 1, kind: "messages", status: "pending", minutes: 4, total: 1, done: 0 } as unknown as StudySession["steps"][number];
const tensePlan = { kind: "messages", minutes: 4, count: 1, due: 0, fresh: 1, topics: [] } as unknown as Today["plan"]["steps"][number];

describe("study steps", () => {
  it("picks the Today state, active first", () => {
    const finished = sessionFixture({ status: "finished", current: null });
    expect(todayState(todayFixture({ active: sessionFixture(), finished }))).toBe("active");
    expect(todayState(todayFixture({ finished }))).toBe("done");
    expect(todayState(todayFixture())).toBe("ready");
    expect(todayState(todayFixture({ plan: { minutes: 0, steps: [] } }))).toBe("empty");
  });

  it("tolerates a step kind it does not know", () => {
    expect(todayState(todayFixture({ plan: { minutes: 4, steps: [tensePlan] } }))).toBe("empty");
    expect(stepName("messages")).toBe("today.step.next");
    expect(sessionTarget(todayFixture({ active: sessionFixture({ steps: [tenseStep] }) }), false)).toBe("/today/");
  });

  it("stays in the session only while its current step is the warm-up", () => {
    expect(sessionTarget(undefined, false)).toBeNull();
    expect(sessionTarget(todayFixture({ active: sessionFixture() }), false)).toBeNull();
    expect(sessionTarget(todayFixture(), false)).toBe("/today/");
    expect(sessionTarget(todayFixture(), true)).toBe("/session/done/");
  });
});
