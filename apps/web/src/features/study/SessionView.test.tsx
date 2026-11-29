import { onlineManager } from "@tanstack/react-query";
import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import type { Review, StudySession, TenseUnit, Today, WarmUp } from "@/platform/api/queries";
import { apiMock, failure, offline, reply, route, settle } from "@/platform/apiMock";
import { cardFixture, chooseItem, meFixture, practiceAnswerFixture, renderWithClient, runFixture, secondCard, sessionFixture, tenseUnitFixture, todayFixture, warmUpFixture } from "@/platform/testing";
import { SessionView } from "@/features/study/SessionView";

const replace = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace, push: vi.fn() }) }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

const me = meFixture({ onboarding: { step: 3, done: true } });
const WARM_UP = "/api/study/sessions/{session_id}/warm-up";
const REVIEWS = "/api/study/sessions/{session_id}/warm-up/reviews";
const COMPLETE = "/api/study/sessions/{session_id}/steps/{position}/complete";

function serve(warmUp: () => ReturnType<typeof reply>, today: Today = todayFixture({ active: sessionFixture() })) {
  route("GET", { "/api/me": () => reply(me), "/api/study/today": () => reply(today), [WARM_UP]: warmUp });
  route("PATCH", { "/api/me/settings": () => reply(me.settings) });
}

function progressTexts(): (string | null)[] {
  return screen.getAllByRole("progressbar", { name: "Warm-up" }).map((bar) => bar.getAttribute("aria-valuetext"));
}

function reviewsSent(): Review[] {
  return apiMock.POST.mock.calls.filter(([path]) => path === REVIEWS).map(([, init]) => (init as { body: Review }).body);
}

beforeEach(() => replace.mockClear());

describe("S01 session, warm-up step (S06 card)", () => {
  it("shows the card, the progress and a disabled Finish (AC-01.5, AC-04.4, AC-04.2)", async () => {
    serve(() => reply(warmUpFixture()));
    renderWithClient(<SessionView />);
    expect(await screen.findByText("bug")).toBeTruthy();
    expect(screen.getByText("noun")).toBeTruthy();
    expect(screen.getByText("What does it mean?")).toBeTruthy();
    expect(screen.getByText("Warm-up · Bugs and testing")).toBeTruthy();
    expect(progressTexts()).toEqual(["1 / 2", "1 / 2"]);
    expect(screen.getByText("Session · 1 of 1")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Finish" })).toHaveProperty("disabled", true);
    expect(screen.queryByLabelText("Type it first (optional)")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Reveal" }));
    const answer = screen.getByRole("status", { name: "Answer" });
    expect(document.activeElement).toBe(answer);
    expect(answer.textContent).toContain("lỗi phần mềm");
    expect(answer.textContent).toContain("I found a bug in the login form.");
    expect(answer.textContent).toContain("find a bug · fix a bug");
    expect(answer.textContent).toContain("Starter · seen 0 times");
    expect(answer.querySelector('[lang="vi"]')?.textContent).toBe("lỗi phần mềm");
  });

  it("runs a Quick 5 session on the warm-up screens with a one-step bar (T5)", async () => {
    serve(() => reply(warmUpFixture()), todayFixture({ active: sessionFixture({ kind: "quick" }) }));
    renderWithClient(<SessionView />);
    expect(await screen.findByText("bug")).toBeTruthy();
    expect(screen.getByText("Session · 1 of 1")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Finish" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: /^Next:/ })).toBeNull();
  });

  it("labels each rating with the interval it schedules (AC-04.3)", async () => {
    serve(() => reply(warmUpFixture()));
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    const group = screen.getByRole("group", { name: "How well did you know it? Next review:" });
    expect([...group.querySelectorAll("button")].map((button) => button.textContent)).toEqual([
      "Again · today",
      "Hard · 1 day",
      "Good · 2 days",
      "Easy · 8 days",
    ]);
  });

  it("rates a card and moves focus to the next prompt, which is a produce card (X10, X11, BR-24)", async () => {
    serve(() => reply(warmUpFixture()));
    route("POST", { [REVIEWS]: () => reply(warmUpFixture([secondCard])) });
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Good\s*·\s*2 days$/ }));
    const prompt = await screen.findByText("ảnh chụp màn hình");
    await waitFor(() => expect(document.activeElement).toBe(prompt));
    expect(prompt.getAttribute("lang")).toBe("vi");
    expect(screen.getByText("Say it in English")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Reveal" }));
    expect(screen.getByText("Starter · seen 1 time")).toBeTruthy();
    expect(progressTexts()).toEqual(["2 / 2", "2 / 2"]);
    const [sent] = reviewsSent();
    expect(sent).toMatchObject({ card_id: cardFixture().id, rating: "good" });
    expect(sent?.id).toMatch(/^[0-9a-f-]{36}$/);
  });

  it("shows the leech notice after the 6th lapse and then the next card (L7, BR-33)", async () => {
    serve(() => reply(warmUpFixture()));
    route("POST", { [REVIEWS]: () => reply({ ...warmUpFixture([secondCard]), paused: { card_id: cardFixture().id, term: "bug", lapses: 6 } }) });
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Again/ }));
    const title = await screen.findByRole("heading", { name: "This one keeps slipping." });
    await waitFor(() => expect(document.activeElement).toBe(title));
    expect(screen.getByText("We paused bug after 6 misses. Bring it back from the library when you are ready.")).toBeTruthy();
    expect(screen.queryByText("ảnh chụp màn hình")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "See it in the library" }));
    expect(screen.getByRole("dialog", { name: "Leave this session?" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Leave" }).getAttribute("href")).toMatch(/^\/learn\/phrases\/?\?mode=library$/);
    fireEvent.click(screen.getByRole("button", { name: "Keep going" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    const prompt = await screen.findByText("ảnh chụp màn hình");
    await waitFor(() => expect(document.activeElement).toBe(prompt));
  });

  it("shows the leech notice and its leave dialog in a Quick 5 session too (T5, L7)", async () => {
    serve(() => reply(warmUpFixture()), todayFixture({ active: sessionFixture({ kind: "quick" }) }));
    route("POST", { [REVIEWS]: () => reply({ ...warmUpFixture([secondCard]), paused: { card_id: cardFixture().id, term: "bug", lapses: 6 } }) });
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Again/ }));
    expect(await screen.findByRole("heading", { name: "This one keeps slipping." })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "See it in the library" }));
    expect(screen.getByRole("dialog", { name: "Leave this session?" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Leave" }).getAttribute("href")).toMatch(/^\/learn\/phrases\/?\?mode=library$/);
    fireEvent.click(screen.getByRole("button", { name: "Keep going" }));
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    expect(await screen.findByText("ảnh chụp màn hình")).toBeTruthy();
    expect(screen.getByText("Session · 1 of 1")).toBeTruthy();
  });

  it("keeps the typed answer only for the current card", async () => {
    serve(() => reply(warmUpFixture([secondCard, cardFixture({ id: "00000000-0000-4000-8000-0000000000c3" })], 2)));
    route("POST", { [REVIEWS]: () => reply(warmUpFixture([{ ...secondCard, id: "00000000-0000-4000-8000-0000000000c4" }], 2)) });
    renderWithClient(<SessionView />);
    const field = await screen.findByLabelText("Type it first (optional)");
    fireEvent.change(field, { target: { value: "screen shot" } });
    fireEvent.click(screen.getByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Easy\s*·\s*8 days$/ }));
    await waitFor(() => expect(screen.getByLabelText("Type it first (optional)")).toHaveProperty("value", ""));
    expect(apiMock.POST.mock.calls.flatMap(([, init]) => JSON.stringify(init))).not.toContain("screen shot");
  });

  it("keeps the rating buttons and focus after a failed save, and reuses the review id on retry", async () => {
    serve(() => reply(warmUpFixture()));
    let calls = 0;
    route("POST", { [REVIEWS]: () => (++calls === 1 ? offline() : reply(warmUpFixture([secondCard]))) });
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    const hard = screen.getByRole("button", { name: /^Hard\s*·\s*1 day$/ });
    hard.focus();
    fireEvent.click(hard);
    expect(hard).toHaveProperty("disabled", false);
    expect(await screen.findByText("We couldn’t save that. Try again.")).toBeTruthy();
    expect(document.activeElement).toBe(hard);
    fireEvent.click(hard);
    await screen.findByText("ảnh chụp màn hình");
    const [first, second] = reviewsSent();
    expect(second?.id).toBe(first?.id);
  });

  it("saves a rating made offline once the learner retries online", async () => {
    serve(() => reply(warmUpFixture()));
    const saved = new Set<string>();
    route("POST", {
      [REVIEWS]: (_path, init) => {
        if (!onlineManager.isOnline()) return offline();
        saved.add((init?.body as Review).id);
        return reply(warmUpFixture([secondCard]));
      },
    });
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    onlineManager.setOnline(false);
    try {
      fireEvent.click(screen.getByRole("button", { name: /^Good\s*·\s*2 days$/ }));
      expect(await screen.findByText("We couldn’t save that. Try again.")).toBeTruthy();
    } finally {
      onlineManager.setOnline(true);
    }
    fireEvent.click(screen.getByRole("button", { name: /^Good\s*·\s*2 days$/ }));
    await screen.findByText("ảnh chụp màn hình");
    expect(saved.size).toBe(1);
    expect(new Set(reviewsSent().map((review) => review.id)).size).toBe(1);
  });

  it("keeps the id after a lost response even for another rating, and treats the conflict as stale", async () => {
    let warmUp: WarmUp = warmUpFixture();
    serve(() => reply(warmUp));
    let calls = 0;
    route("POST", {
      [REVIEWS]: () => {
        if (++calls === 1) return offline();
        warmUp = warmUpFixture([secondCard]);
        return failure(409, { error: { code: "review_conflict" } });
      },
    });
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Hard\s*·\s*1 day$/ }));
    expect(await screen.findByText("We couldn’t save that. Try again.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /^Good\s*·\s*2 days$/ }));
    expect(await screen.findByText("ảnh chụp màn hình")).toBeTruthy();
    expect(screen.getByText("Updated on another device.")).toBeTruthy();
    const [first, second] = reviewsSent();
    expect(second).toMatchObject({ id: first?.id, rating: "good" });
  });

  it("refetches and says so when another device moved the session on (X6)", async () => {
    let warmUp: WarmUp = warmUpFixture();
    serve(() => reply(warmUp));
    route("POST", {
      [REVIEWS]: () => {
        warmUp = warmUpFixture([secondCard]);
        return failure(409, { error: { code: "card_not_in_queue" } });
      },
    });
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Again\s*·\s*today$/ }));
    expect(await screen.findByText("ảnh chụp màn hình")).toBeTruthy();
    expect(screen.getByRole("status", { name: "" }).textContent).toBe("Updated on another device.");
  });

  it("finishes the warm-up and opens Session done without passing through Today", async () => {
    const finished = sessionFixture({ status: "finished", current: null, summary: { minutes_spent: 3, right: 2, total: 2, topics: [], misses: [], tomorrow_due: 0, tense: null } });
    let today = todayFixture({ active: sessionFixture() });
    route("GET", { "/api/me": () => reply(me), "/api/study/today": () => reply(today), [WARM_UP]: () => reply(warmUpFixture([])) });
    route("POST", {
      [COMPLETE]: () => {
        today = todayFixture({ finished });
        return reply(finished);
      },
    });
    renderWithClient(<SessionView />);
    const heading = await screen.findByRole("heading", { name: "Warm-up done" });
    await waitFor(() => expect(document.activeElement).toBe(heading));
    const finishButtons = screen.getAllByRole("button", { name: "Finish" });
    expect(finishButtons.map((button) => (button as HTMLButtonElement).disabled)).toEqual([false, false]);
    fireEvent.click(finishButtons[1] as HTMLElement);
    await waitFor(() => expect(replace).toHaveBeenCalled());
    await settle(20);
    expect(replace.mock.calls).toEqual([["/session/done/"]]);
    expect(apiMock.POST).toHaveBeenCalledWith(COMPLETE, { params: { path: { session_id: sessionFixture().id, position: 1 } } });
  });

  it("says so when Finish meets a step another device changed", async () => {
    let warmUp = warmUpFixture([]);
    serve(() => reply(warmUp));
    route("POST", {
      [COMPLETE]: () => {
        warmUp = warmUpFixture([secondCard]);
        return failure(409, { error: { code: "step_not_finished" } });
      },
    });
    renderWithClient(<SessionView />);
    await screen.findByRole("heading", { name: "Warm-up done" });
    fireEvent.click(screen.getAllByRole("button", { name: "Finish" })[0] as HTMLElement);
    expect(await screen.findByText("ảnh chụp màn hình")).toBeTruthy();
    expect(screen.getByText("Updated on another device.")).toBeTruthy();
  });

  it("shows the newest error after a Finish conflict", async () => {
    let warmUp = warmUpFixture([]);
    serve(() => reply(warmUp));
    route("POST", {
      [COMPLETE]: () => {
        warmUp = warmUpFixture([secondCard]);
        return failure(409, { error: { code: "step_not_finished" } });
      },
      [REVIEWS]: () => offline(),
    });
    renderWithClient(<SessionView />);
    await screen.findByRole("heading", { name: "Warm-up done" });
    fireEvent.click(screen.getAllByRole("button", { name: "Finish" })[0] as HTMLElement);
    expect(await screen.findByText("Updated on another device.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Good\s*·/ }));
    expect(await screen.findByText("We couldn’t save that. Try again.")).toBeTruthy();
    expect(screen.queryByText("Updated on another device.")).toBeNull();
  });

  it.each([502, 504])("reuses the review id after a %i, which may have saved", async (status) => {
    serve(() => reply(warmUpFixture()));
    let calls = 0;
    route("POST", { [REVIEWS]: () => (++calls === 1 ? failure(status) : reply(warmUpFixture([secondCard]))) });
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Hard\s*·\s*1 day$/ }));
    expect(await screen.findByText("We couldn’t save that. Try again.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /^Good\s*·\s*2 days$/ }));
    await screen.findByText("ảnh chụp màn hình");
    const [first, second] = reviewsSent();
    expect(second).toMatchObject({ id: first?.id, rating: "good" });
  });

  it("offers Retry when the queue fails to load", async () => {
    serve(() => failure(422));
    renderWithClient(<SessionView />);
    expect(await screen.findByText("We couldn't load this page")).toBeTruthy();
  });

  it("waits on a skeleton when the session ended elsewhere, and offers Retry if Today cannot reload", async () => {
    let todayCalls = 0;
    route("GET", {
      "/api/me": () => reply(me),
      "/api/study/today": () => (++todayCalls === 1 ? reply(todayFixture({ active: sessionFixture() })) : failure(422)),
      [WARM_UP]: () => failure(409, { error: { code: "session_not_active" } }),
    });
    renderWithClient(<SessionView />);
    expect(await screen.findByText("We couldn't load this page")).toBeTruthy();
    expect(replace).not.toHaveBeenCalled();
  });

  it("asks before leaving and keeps the session (T1)", async () => {
    serve(() => reply(warmUpFixture()));
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Leave session" }));
    expect(screen.getByRole("dialog", { name: "Leave this session?" })).toBeTruthy();
    expect(screen.getByText("Your progress is saved. You can continue until 04:00.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Leave" }).getAttribute("href")).toMatch(/^\/today\/?$/);
    fireEvent.click(screen.getByRole("button", { name: "Keep going" }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("goes back to Today without an active session", async () => {
    serve(() => reply(warmUpFixture()), todayFixture());
    renderWithClient(<SessionView />);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/today/"));
    expect(apiMock.GET.mock.calls.some(([path]) => path === WARM_UP)).toBe(false);
  });

  it("goes back to Today when the current step is one it does not know", async () => {
    const tense = { position: 1, kind: "messages", status: "pending", minutes: 4, total: 1, done: 0 } as unknown as StudySession["steps"][number];
    serve(() => reply(warmUpFixture()), todayFixture({ active: sessionFixture({ steps: [tense] }) }));
    renderWithClient(<SessionView />);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/today/"));
  });

  it("shows a skeleton card while the queue loads (X9)", async () => {
    serve(() => new Promise(() => undefined));
    renderWithClient(<SessionView />);
    await waitFor(() => expect(document.querySelectorAll('[role="status"] > [aria-hidden="true"]')).toHaveLength(4));
  });
});

const UNIT = "/api/tenses/units/{unit_id}";
const ACK = "/api/tenses/units/{unit_id}/steps/{n}/complete";
const warmUpStep = { position: 1, kind: "warm_up", status: "done", minutes: 2, total: 2, done: 2 } as const;
const tenseStep = { position: 2, kind: "tense", status: "pending", minutes: 2, total: 1, done: 0, unit_id: "A2-T-01", title: "Past Simple", unit_step: 1, step_key: "concept" } as const;

describe("S01 session, tense step (S05 unit)", () => {
  it("labels the warm-up Finish as the way to the tense step (AC-01.5)", async () => {
    const session = sessionFixture({ steps: [{ ...warmUpStep, status: "pending", done: 0 }, tenseStep] });
    serve(() => reply(warmUpFixture([])), todayFixture({ active: session }));
    renderWithClient(<SessionView />);
    await screen.findByRole("heading", { name: "Warm-up done" });
    expect(screen.getByText("Session · 1 of 2")).toBeTruthy();
    expect(screen.getAllByRole("button", { name: "Next: Tense path" }).length).toBeGreaterThan(0);
  });

  it("runs the concept step, then finishes the session (AC-01.2, D25)", async () => {
    const session = sessionFixture({ current: 2, steps: [warmUpStep, tenseStep] });
    const finished = sessionFixture({ status: "finished", current: null, steps: [warmUpStep, { ...tenseStep, status: "done", done: 1 }] });
    let today = todayFixture({ active: session });
    route("GET", { "/api/me": () => reply(me), "/api/study/today": () => reply(today), [UNIT]: () => reply(tenseUnitFixture()) });
    route("POST", {
      [ACK]: () => reply(tenseUnitFixture({ step: 2, steps: tenseUnitFixture().steps.map((step) => ({ ...step, done: step.n === 1 })) })),
      [COMPLETE]: () => {
        today = todayFixture({ finished });
        return reply(finished);
      },
    });
    renderWithClient(<SessionView />);

    const heading = await screen.findByRole("heading", { level: 1, name: "Past Simple" });
    await waitFor(() => expect(document.activeElement).toBe(heading));
    expect(screen.getByText("Unit 1 · A2 · step 1 of 4")).toBeTruthy();
    expect(screen.getByText("Session · 2 of 2")).toBeTruthy();
    expect(screen.getByRole("article", { name: "Lesson: Past Simple" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Finish" })).toHaveProperty("disabled", true);
    expect(screen.getAllByRole("progressbar", { name: "Tense path" })[0]?.getAttribute("aria-valuetext")).toBe("0 / 1");

    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    const done = await screen.findByRole("heading", { name: "Step done" });
    await waitFor(() => expect(document.activeElement).toBe(done));
    expect(apiMock.POST).toHaveBeenCalledWith(ACK, { params: { path: { unit_id: "A2-T-01", n: 1 } } });
    const finishButtons = screen.getAllByRole("button", { name: "Finish" });
    expect(finishButtons.every((button) => !(button as HTMLButtonElement).disabled)).toBe(true);

    fireEvent.click(finishButtons[0] as HTMLElement);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/session/done/"));
    expect(apiMock.POST).toHaveBeenCalledWith(COMPLETE, { params: { path: { session_id: session.id, position: 2 } } });
  });

  it("offers Retry when the unit fails to load", async () => {
    const session = sessionFixture({ current: 2, steps: [warmUpStep, tenseStep] });
    route("GET", { "/api/me": () => reply(me), "/api/study/today": () => reply(todayFixture({ active: session })), [UNIT]: () => failure(422) });
    renderWithClient(<SessionView />);
    expect(await screen.findByText("We couldn't load this page")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Finish" })).toHaveProperty("disabled", true);
  });

  const practiceStep = { ...tenseStep, unit_step: 3, step_key: "practice", total: 3 } as const;
  const atPractice = (practice: TenseUnit["practice"]) =>
    tenseUnitFixture({ step: 3, steps: tenseUnitFixture().steps.map((s) => ({ ...s, done: s.n <= 2 })), practice });

  function serveTense(unit: () => ReturnType<typeof reply>, step: StudySession["steps"][number] = practiceStep) {
    const session = sessionFixture({ current: 2, steps: [warmUpStep, step] });
    route("GET", { "/api/me": () => reply(me), "/api/study/today": () => reply(todayFixture({ active: session })), [UNIT]: unit });
    return session;
  }

  it("lets Finish through when the unit was retired (404) or has no practice items", async () => {
    serveTense(() => failure(404, { error: { code: "unit_not_found" } }));
    const { unmount } = renderWithClient(<SessionView />);
    expect(await screen.findByRole("heading", { name: "Step done" })).toBeTruthy();
    expect(screen.getAllByRole("button", { name: "Finish" }).every((button) => !(button as HTMLButtonElement).disabled)).toBe(true);
    unmount();

    serveTense(() => reply(atPractice({ count: 0, passed: false, fails: 0, best: null, run: null })));
    renderWithClient(<SessionView />);
    expect(await screen.findByRole("heading", { name: "Step done" })).toBeTruthy();
  });

  it("says what to do on the practice step after a fail in Learn (B2)", async () => {
    serveTense(() => reply(atPractice({ count: 3, passed: false, fails: 1, best: { right: 1, total: 3 }, run: null })));
    renderWithClient(<SessionView />);
    expect(await screen.findByText("Unit 2 opens when you score 80% or more in practice.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Try again" })).toBeTruthy();
  });

  it("counts like the card during feedback and names the run's last button See result (B7)", async () => {
    const run = runFixture({ total: 3 });
    serveTense(() => reply(atPractice({ count: 3, passed: false, fails: 0, best: null, run: null })));
    route("POST", {
      "/api/tenses/units/{unit_id}/practice": () => reply(run, 201),
      "/api/practice/runs/{run_id}/answers": () => reply({ answer: practiceAnswerFixture(), run: { ...run, done: 1, right: 1, position: 2, item: { ...chooseItem, id: "P2" } } }),
    });
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Practise this · 3 questions" }));
    fireEvent.click(await screen.findByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    await screen.findByRole("button", { name: "Next" });
    expect(screen.getAllByRole("progressbar", { name: "Tense path" })[0]?.getAttribute("aria-valuetext")).toBe("1 / 3");
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    await waitFor(() => expect(screen.getAllByRole("progressbar", { name: "Tense path" })[0]?.getAttribute("aria-valuetext")).toBe("2 / 3"));
  });

  it("clears a Finish error once the learner acts again", async () => {
    let step: StudySession["steps"][number] = { ...practiceStep, done: 3 };
    route("GET", {
      "/api/me": () => reply(me),
      "/api/study/today": () => reply(todayFixture({ active: sessionFixture({ current: 2, steps: [warmUpStep, step] }) })),
      [UNIT]: () => reply(atPractice({ count: 3, passed: false, fails: 1, best: null, run: null })),
    });
    route("POST", {
      [COMPLETE]: () => {
        step = practiceStep;
        return failure(409, { error: { code: "step_not_finished" } });
      },
      "/api/tenses/units/{unit_id}/practice": () => new Promise(() => undefined),
    });
    renderWithClient(<SessionView />);
    await screen.findByRole("heading", { name: "Step done" });
    fireEvent.click(screen.getAllByRole("button", { name: "Finish" })[0] as HTMLElement);
    expect(await screen.findByText("Updated on another device.")).toBeTruthy();
    fireEvent.click(await screen.findByRole("button", { name: "Try again" }));
    await waitFor(() => expect(screen.queryByText("Updated on another device.")).toBeNull());
  });
});

const PRACTICE = "/api/study/sessions/{session_id}/practice";
const practiceStep = { position: 3, kind: "practice", status: "pending", minutes: 4, set_id: "A2", set_kind: "level", level: "A2", total: 7, done: 0, run_id: null, available: true } as const;
const doneTense = { ...tenseStep, status: "done", done: 1 } as const;

describe("S01 session, practice step (S15 set)", () => {
  it("names the tense Finish as the way to the practice set (AC-01.5)", async () => {
    const session = sessionFixture({ current: 2, steps: [warmUpStep, tenseStep, practiceStep] });
    route("GET", { "/api/me": () => reply(me), "/api/study/today": () => reply(todayFixture({ active: session })), [UNIT]: () => reply(tenseUnitFixture()) });
    renderWithClient(<SessionView />);
    expect(await screen.findByText("Session · 2 of 3")).toBeTruthy();
    expect(screen.getAllByRole("button", { name: "Next: Practice set" }).length).toBeGreaterThan(0);
  });

  it("starts the session's set, runs it and enables Finish after See result (AC-01.2, AC-01.3)", async () => {
    const session = sessionFixture({ current: 3, steps: [warmUpStep, doneTense, practiceStep] });
    const last = runFixture({ kind: "set", ref: "A2", total: 7, position: 7, done: 6, right: 6 });
    const done = runFixture({ kind: "set", ref: "A2", status: "done", total: 7, position: 7, done: 7, right: 7, item: null });
    route("GET", { "/api/me": () => reply(me), "/api/study/today": () => reply(todayFixture({ active: session })) });
    route("POST", { [PRACTICE]: () => reply(last), "/api/practice/runs/{run_id}/answers": () => reply({ answer: practiceAnswerFixture(), run: done }) });
    renderWithClient(<SessionView />);
    expect(await screen.findByText("Session · 3 of 3")).toBeTruthy();
    expect((await screen.findAllByRole("progressbar", { name: "Set progress" }))[0]?.getAttribute("aria-valuetext")).toBe("A2 set · 7 / 7");
    expect(apiMock.POST).toHaveBeenCalledWith(PRACTICE, { params: { path: { session_id: session.id } } });
    expect(screen.getByRole("button", { name: "Finish" })).toHaveProperty("disabled", true);

    fireEvent.click(screen.getByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    fireEvent.click(await screen.findByRole("button", { name: "See result" }));
    const heading = await screen.findByRole("heading", { name: "Set done" });
    await waitFor(() => expect(document.activeElement).toBe(heading));
    expect(screen.getByText("7 of 7 right first time")).toBeTruthy();
    expect(screen.getAllByRole("button", { name: "Finish" }).every((button) => !(button as HTMLButtonElement).disabled)).toBe(true);
  });

  it("lets Finish through when no set is available, without starting one", async () => {
    const session = sessionFixture({ current: 3, steps: [warmUpStep, doneTense, { ...practiceStep, available: false }] });
    route("GET", { "/api/me": () => reply(me), "/api/study/today": () => reply(todayFixture({ active: session })) });
    renderWithClient(<SessionView />);
    expect(await screen.findByRole("heading", { name: "Nothing left to practise tonight." })).toBeTruthy();
    expect(screen.getAllByRole("button", { name: "Finish" }).every((button) => !(button as HTMLButtonElement).disabled)).toBe(true);
    expect(apiMock.POST.mock.calls.filter(([path]) => path === PRACTICE)).toEqual([]);
    expect(screen.getAllByRole("progressbar", { name: "Practice" }).map((bar) => bar.getAttribute("aria-valuetext"))).toContain("1 / 1");
  });

  it("reloads Today instead of offering Retry when the step moved on (409)", async () => {
    const session = sessionFixture({ current: 3, steps: [warmUpStep, doneTense, practiceStep] });
    let todays = 0;
    route("GET", { "/api/me": () => reply(me), "/api/study/today": () => (++todays, reply(todayFixture({ active: session }))) });
    route("POST", { [PRACTICE]: () => failure(409, { error: { code: "step_not_finished" } }) });
    renderWithClient(<SessionView />);
    expect(await screen.findByText("Session · 3 of 3")).toBeTruthy();
    await waitFor(() => expect(todays).toBeGreaterThan(1));
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
  });

  it("lets Finish through when the set has nothing left to practise (409)", async () => {
    const session = sessionFixture({ current: 3, steps: [warmUpStep, doneTense, { ...practiceStep, set_id: "missed", set_kind: "missed", level: null }] });
    route("GET", { "/api/me": () => reply(me), "/api/study/today": () => reply(todayFixture({ active: session })) });
    route("POST", { [PRACTICE]: () => failure(409, { error: { code: "nothing_to_practise" } }) });
    renderWithClient(<SessionView />);
    expect(await screen.findByRole("heading", { name: "Nothing left to practise tonight." })).toBeTruthy();
  });

  it("shows the result of a set finished before a reload", async () => {
    const session = sessionFixture({ current: 3, steps: [warmUpStep, doneTense, { ...practiceStep, done: 7, run_id: "00000000-0000-4000-8000-0000000000d1" }] });
    route("GET", { "/api/me": () => reply(me), "/api/study/today": () => reply(todayFixture({ active: session })) });
    route("POST", { [PRACTICE]: () => reply(runFixture({ kind: "set", ref: "A2", status: "done", total: 7, position: 7, done: 7, right: 4, item: null })) });
    renderWithClient(<SessionView />);
    expect(await screen.findByText("4 of 7 right first time")).toBeTruthy();
    expect(screen.getByText("3 came back")).toBeTruthy();
  });
});
