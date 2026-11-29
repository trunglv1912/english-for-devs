import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import type { StudySession, Today } from "@/platform/api/queries";
import { failure, reply, route } from "@/platform/apiMock";
import { meFixture, practiceSetsFixture, renderWithClient, sessionFixture, todayFixture } from "@/platform/testing";
import { SessionDoneView, tenseLines } from "@/features/study/SessionDoneView";

const replace = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace, push: vi.fn() }) }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

type Summary = NonNullable<StudySession["summary"]>;
type Tense = NonNullable<Summary["tense"]>;

const summary: Summary = {
  minutes_spent: 3,
  right: 5,
  total: 6,
  topics: [{ name: "Bugs and testing", right: 5, total: 6, next_review_days: 1, strength: 1 }],
  misses: [{ term: "crash", meaning_vi: "bị sập, văng app", example: "The app crashes on startup." }],
  tomorrow_due: 4,
  tense: null,
};

function serve(today: Today) {
  route("GET", { "/api/me": () => reply(meFixture({ onboarding: { step: 3, done: true } })), "/api/study/today": () => reply(today) });
  route("PATCH", { "/api/me/settings": () => reply(meFixture().settings) });
}

function finishedWith(values: Partial<Summary>): Today {
  return todayFixture({
    habit: { streak_days: 13, week_done: 5, strip: Array(14).fill(true) },
    finished: sessionFixture({ status: "finished", current: null, summary: { ...summary, ...values } }),
  });
}

describe("S01 Session done", () => {
  it("shows the score, the habit tiles, topics and misses, with focus on the heading (AC-01.4)", async () => {
    serve(finishedWith({}));
    renderWithClient(<SessionDoneView />);
    const heading = await screen.findByRole("heading", { level: 1, name: "5 of 6 correct" });
    await waitFor(() => expect(document.activeElement).toBe(heading));
    expect(screen.getByText("Session done · 3 min")).toBeTruthy();
    expect(screen.getByText("Strong set. One more look at the items below will fix the rest.")).toBeTruthy();
    expect(screen.getByText("13 days")).toBeTruthy();
    expect(screen.getByText("5 of 7")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Strength 1 of 5" })).toBeTruthy();
    expect(screen.getByText("5 of 6 right · next review in 1 day")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Look at these again" })).toBeTruthy();
    expect(screen.getByText("bị sập, văng app").getAttribute("lang")).toBe("vi");
    expect(screen.getByText("Tomorrow: 4 phrases due. Your progress is saved.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Back to Today" }).getAttribute("href")).toMatch(/^\/today\/?$/);
  });

  it("leaves out the misses when there are none", async () => {
    serve(finishedWith({ right: 6, misses: [], minutes_spent: null, tomorrow_due: 1 }));
    renderWithClient(<SessionDoneView />);
    expect(await screen.findByText("Clean set. See you tomorrow.")).toBeTruthy();
    expect(screen.getByText("Session done")).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Look at these again" })).toBeNull();
    expect(screen.getByText("Tomorrow: 1 phrase due. Your progress is saved.")).toBeTruthy();
  });

  it("names the tense step under the score (AC-01.2, D25)", async () => {
    const tense: Tense = { unit_id: "A2-T-01", title: "Past Simple", unit_step: 1, step_key: "concept", practice: null, unit_done: false, opened: null };
    serve(finishedWith({ tense }));
    renderWithClient(<SessionDoneView />);
    expect(await screen.findByRole("heading", { level: 1, name: "5 of 6 correct" })).toBeTruthy();
    expect(screen.getByText("Past Simple · step 1 of 4 done").tagName).toBe("LI");
  });

  it("leads with the tense line when there was no warm-up, and says which unit opened (AC-05.2)", async () => {
    const tense: Tense = {
      unit_id: "A2-T-01",
      title: "Past Simple",
      unit_step: 3,
      step_key: "practice",
      practice: { right: 3, total: 3, passed: true },
      unit_done: false,
      opened: { id: "A2-T-02", title: "Past Continuous" },
    };
    serve(finishedWith({ right: 0, total: 0, topics: [], misses: [], tense }));
    renderWithClient(<SessionDoneView />);
    const heading = await screen.findByRole("heading", { level: 1, name: "Past Simple · practice passed" });
    await waitFor(() => expect(document.activeElement).toBe(heading));
    expect(screen.getByText("Past Continuous is open.")).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "By topic" })).toBeNull();
  });

  it("leads with the practice score when a session had no warm-up but a practice set", async () => {
    const tense: Tense = { unit_id: "A2-T-01", title: "Past Simple", unit_step: 1, step_key: "concept", practice: null, unit_done: false, opened: null };
    const practice = { set_id: "A2", set_kind: "level", right: 5, total: 7, returned: 2 } as const;
    serve(finishedWith({ right: 0, total: 0, topics: [], misses: [], tense, practice }));
    renderWithClient(<SessionDoneView />);
    expect(await screen.findByRole("heading", { level: 1, name: "Practice: 5 of 7 right first time" })).toBeTruthy();
    expect(screen.getByText("Past Simple · step 1 of 4 done").tagName).toBe("LI");
  });

  it("says when the session earned a streak freeze (AC-01.8)", async () => {
    serve(finishedWith({ freeze_earned: true }));
    renderWithClient(<SessionDoneView />);
    expect(await screen.findByText("You earned a streak freeze.")).toBeTruthy();
  });

  it("says nothing about freezes when none was earned", async () => {
    serve(finishedWith({ freeze_earned: false }));
    renderWithClient(<SessionDoneView />);
    await screen.findByRole("heading", { level: 1 });
    expect(screen.queryByText("You earned a streak freeze.")).toBeNull();
  });

  it("gives the score of a failed practice run", () => {
    const practice = { right: 1, total: 3, passed: false };
    const tense: Tense = { unit_id: "A2-T-01", title: "Past Simple", unit_step: 3, step_key: "practice", practice, unit_done: false, opened: null };
    expect(tenseLines(tense)).toEqual(["Past Simple · 1 of 3 right"]);
    expect(tenseLines({ ...tense, practice: { ...practice, right: 3, passed: true } })).toEqual(["Past Simple · practice passed"]);
  });

  it("offers Retry when the summary fails to load", async () => {
    route("GET", { "/api/me": () => reply(meFixture({ onboarding: { step: 3, done: true } })), "/api/study/today": () => failure(422) });
    renderWithClient(<SessionDoneView />);
    expect(await screen.findByText("We couldn't load this page")).toBeTruthy();
    expect(replace).not.toHaveBeenCalled();
  });

  it("goes to Today when nothing was finished today", async () => {
    serve(todayFixture());
    renderWithClient(<SessionDoneView />);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/today/"));
  });

  it("adds the practice line and offers the misses (AC-01.4, AC-11.2)", async () => {
    const practice = { set_id: "A2", set_kind: "level", right: 5, total: 7, returned: 2 } as const;
    route("GET", {
      "/api/me": () => reply(meFixture({ onboarding: { step: 3, done: true } })),
      "/api/study/today": () => reply(finishedWith({ practice })),
      "/api/practice/sets": () => reply(practiceSetsFixture()),
    });
    renderWithClient(<SessionDoneView />);
    expect((await screen.findByText("Practice: 5 of 7 right first time")).tagName).toBe("LI");
    expect((await screen.findByRole("link", { name: "Practise the 3 misses now" })).getAttribute("href")).toMatch(/\/learn\/practice\/?\?set=missed$/);
  });
});
