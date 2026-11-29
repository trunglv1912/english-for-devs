import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import type { Today } from "@/platform/api/queries";
import { apiMock, failure, reply, route, settle } from "@/platform/apiMock";
import { meFixture, optionsFixture, renderWithClient, sessionFixture, tenseUnitFixture, todayFixture } from "@/platform/testing";
import { TodayView } from "@/features/today/TodayView";

const replace = vi.fn();
const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace, push }) }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

const me = meFixture({ onboarding: { step: 3, done: true } });

function serve(today: Today | (() => ReturnType<typeof reply>)) {
  route("GET", {
    "/api/me": () => reply(me),
    "/api/meta/options": () => reply(optionsFixture),
    "/api/study/today": typeof today === "function" ? today : () => reply(today),
  });
  route("PATCH", { "/api/me/settings": (_path, init) => reply({ ...me.settings, ...(init?.body as object) }) });
}

beforeEach(() => {
  replace.mockClear();
  push.mockClear();
});

describe("S01 Today", () => {
  it("lists tonight's plan with the habit line and the docked Start (AC-01.3, AC-01.8)", async () => {
    serve(todayFixture());
    renderWithClient(<TodayView />);
    expect(await screen.findByText("Warm-up · 6 phrases")).toBeTruthy();
    expect(screen.getByText("Bugs and testing · Meetings")).toBeTruthy();
    expect(screen.getByText("12-day streak · 5 of 7 this week")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Practised on 12 of the last 14 days" })).toBeTruthy();
    expect(screen.getByText("1 step · ~2 min")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Start · about 2 min" })).toBeTruthy();
  });

  it("shows only the week count without a streak", async () => {
    serve(todayFixture({ habit: { streak_days: 0, week_done: 0, strip: Array(14).fill(false) } }));
    renderWithClient(<TodayView />);
    expect(await screen.findByText("0 of 7 this week")).toBeTruthy();
  });

  it("saves the session length and shows the saved value (AC-01.1)", async () => {
    serve(todayFixture());
    renderWithClient(<TodayView />);
    fireEvent.click(await screen.findByRole("radio", { name: "20 min" }));
    await waitFor(() => expect(apiMock.PATCH).toHaveBeenCalledWith("/api/me/settings", { body: { session_minutes: 20 } }));
    expect(screen.getByRole("radio", { name: "20 min" })).toHaveProperty("checked", true);
  });

  it("starts the session and opens it", async () => {
    serve(todayFixture());
    route("POST", { "/api/study/sessions": () => reply(sessionFixture(), 201) });
    renderWithClient(<TodayView />);
    fireEvent.click(await screen.findByRole("button", { name: "Start · about 2 min" }));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/session/"));
    expect(replace).not.toHaveBeenCalledWith("/session/");
    expect(apiMock.POST).toHaveBeenCalledWith("/api/study/sessions", { body: { restart: false, kind: "full" } });
  });

  it("adds the freeze count to the habit line and names the frozen days (AC-01.8, D94)", async () => {
    const frozen = Array.from({ length: 14 }, (_, index) => index === 12);
    const strip = Array.from({ length: 14 }, (_, index) => index < 12);
    serve(todayFixture({ habit: { streak_days: 12, week_done: 4, strip, freezes: 1, next_freeze_in: 3, frozen } }));
    const { container } = renderWithClient(<TodayView />);
    expect(await screen.findByText("12-day streak · 4 of 7 this week · 1 freeze")).toBeTruthy();
    expect(screen.getByText("1 freeze used")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Practised on 12 of the last 14 days, 1 freeze used" })).toBeTruthy();
    expect(container.querySelectorAll('[role="img"] i')).toHaveLength(14);
  });

  it("counts several frozen days in the key and the strip label", async () => {
    const frozen = Array.from({ length: 14 }, (_, index) => index === 4 || index === 9);
    const strip = Array.from({ length: 14 }, (_, index) => index > 9);
    serve(todayFixture({ habit: { streak_days: 4, week_done: 4, strip, freezes: 0, next_freeze_in: 3, frozen } }));
    renderWithClient(<TodayView />);
    expect(await screen.findByText("2 freezes used")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Practised on 4 of the last 14 days, 2 freezes used" })).toBeTruthy();
  });

  it("leaves the frozen-day key out when no day was frozen", async () => {
    serve(todayFixture({ habit: { streak_days: 0, week_done: 0, strip: Array(14).fill(false), freezes: 0, next_freeze_in: 5, frozen: Array(14).fill(false) } }));
    renderWithClient(<TodayView />);
    expect(await screen.findByText("0 of 7 this week · 0 freezes")).toBeTruthy();
    expect(screen.queryByText(/freezes? used/)).toBeNull();
    expect(screen.getByRole("img", { name: "Practised on 0 of the last 14 days" })).toBeTruthy();
  });

  it("welcomes the learner back when a freeze kept the streak, with the catch-up and Start catch-up (T2, T3)", async () => {
    const catchUp = { tonight: 40, due_total: 200, days: 5 };
    serve(todayFixture({ welcome: { kind: "freeze_kept", streak_days: 12, missed_days: 1 }, catch_up: catchUp }));
    route("POST", { "/api/study/sessions": () => reply(sessionFixture(), 201) });
    renderWithClient(<TodayView />);
    const card = await screen.findByRole("region", { name: "Welcome back" });
    expect(card.textContent).toContain("A freeze kept your 12-day streak.");
    expect(card.textContent).toContain("Tonight is a short catch-up.");
    expect(card.textContent).not.toMatch(/\bmissed\b|\b1 day/);
    fireEvent.click(screen.getByRole("button", { name: "Start catch-up" }));
    await waitFor(() => expect(apiMock.POST).toHaveBeenCalledWith("/api/study/sessions", { body: { restart: false, kind: "full" } }));
  });

  it("offers a new streak after a break, with the usual Start (T2)", async () => {
    serve(todayFixture({ welcome: { kind: "new_streak", streak_days: 0, missed_days: 9 } }));
    renderWithClient(<TodayView />);
    const card = await screen.findByRole("region", { name: "Welcome back" });
    expect(card.textContent).toContain("Start a new streak tonight.");
    expect(card.textContent).not.toContain("catch-up");
    expect(screen.getByRole("button", { name: "Start · about 2 min" })).toBeTruthy();
  });

  it("keeps the welcome above a session in progress until tonight's session is finished (BR-34)", async () => {
    serve(todayFixture({ welcome: { kind: "freeze_kept", streak_days: 12, missed_days: 1 }, active: sessionFixture() }));
    renderWithClient(<TodayView />);
    const card = await screen.findByRole("region", { name: "Welcome back" });
    expect(card.textContent).toContain("A freeze kept your 12-day streak.");
    expect(screen.getByRole("heading", { name: "Continue tonight’s session" })).toBeTruthy();
    expect(card.compareDocumentPosition(screen.getByRole("heading", { name: "Continue tonight’s session" })) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("offers Quick 5 under the plan and starts a quick session (T5)", async () => {
    serve(todayFixture({ quick: { cards: 6, minutes: 2 } }));
    route("POST", { "/api/study/sessions": () => reply(sessionFixture({ kind: "quick" }), 201) });
    renderWithClient(<TodayView />);
    const card = await screen.findByRole("region", { name: "Only 5 minutes?" });
    expect(card.textContent).toContain("Review 6 phrases. Counts as a light session.");
    fireEvent.click(within(card).getByRole("button", { name: "Quick 5" }));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/session/"));
    expect(apiMock.POST).toHaveBeenCalledWith("/api/study/sessions", { body: { restart: false, kind: "quick" } });
  });

  it("shows no welcome or Quick 5 card when the API sends none", async () => {
    serve(todayFixture({ welcome: null, quick: null }));
    renderWithClient(<TodayView />);
    await screen.findByText("Warm-up · 6 phrases");
    expect(screen.queryByRole("region", { name: "Welcome back" })).toBeNull();
    expect(screen.queryByRole("region", { name: "Only 5 minutes?" })).toBeNull();
  });

  it("starts a quick session over as a quick session (T1, T5)", async () => {
    serve(todayFixture({ active: sessionFixture({ kind: "quick" }) }));
    route("POST", { "/api/study/sessions": () => reply(sessionFixture({ kind: "quick" }), 201) });
    renderWithClient(<TodayView />);
    fireEvent.click(await screen.findByRole("button", { name: "Start over" }));
    await waitFor(() => expect(apiMock.POST).toHaveBeenCalledWith("/api/study/sessions", { body: { restart: true, kind: "quick" } }));
  });

  it("says when nothing is due (T4)", async () => {
    serve(todayFixture({ plan: { minutes: 0, steps: [] } }));
    renderWithClient(<TodayView />);
    expect(await screen.findByRole("heading", { name: "Nothing due tonight" })).toBeTruthy();
    expect(screen.getByText("You’re all caught up.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Start/ })).toBeNull();
  });

  it("shows the catch-up line when more than 40 are due (T3)", async () => {
    serve(todayFixture({ catch_up: { due_total: 200, tonight: 40, days: 4 } }));
    renderWithClient(<TodayView />);
    expect(await screen.findByText("40 tonight. The rest are spread over 4 days")).toBeTruthy();
  });

  it("offers Continue and Start over for a session in progress, and hides the plan (T1)", async () => {
    serve(todayFixture({ active: sessionFixture() }));
    route("POST", { "/api/study/sessions": () => reply(sessionFixture({ id: "00000000-0000-4000-8000-0000000000a2" }), 201) });
    renderWithClient(<TodayView />);
    expect(await screen.findByRole("heading", { name: "Continue tonight’s session" })).toBeTruthy();
    expect(screen.getByText("Step 1 of 1 · Warm-up · 2 min left")).toBeTruthy();
    expect(screen.getByText("Saved until 04:00.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Continue" }).getAttribute("href")).toMatch(/^\/session\/?$/);
    expect(screen.queryByText("Warm-up · 6 phrases")).toBeNull();
    expect(screen.queryByRole("button", { name: /Start ·/ })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Start over" }));
    await waitFor(() => expect(apiMock.POST).toHaveBeenCalledWith("/api/study/sessions", { body: { restart: true, kind: "full" } }));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/session/"));
  });

  it("names the tense step when tonight had no warm-up, not 0 phrases (D25)", async () => {
    const tense = { unit_id: "A2-T-01", title: "Past Simple", unit_step: 1, step_key: "concept", practice: null, unit_done: false, opened: null } as const;
    const summary = { minutes_spent: 2, right: 0, total: 0, topics: [], misses: [], tomorrow_due: 0, tense };
    serve(todayFixture({ plan: { minutes: 0, steps: [] }, finished: sessionFixture({ status: "finished", current: null, summary }) }));
    renderWithClient(<TodayView />);
    expect(await screen.findByText("Past Simple · step 1 of 4 done")).toBeTruthy();
    expect(screen.queryByText("0 phrases reviewed.")).toBeNull();
  });

  it("names the practice set when tonight had only practice, not 0 phrases", async () => {
    const practice = { set_id: "A2", set_kind: "level", right: 5, total: 7, returned: 2 } as const;
    const summary = { minutes_spent: 4, right: 0, total: 0, topics: [], misses: [], tomorrow_due: 0, tense: null, practice };
    serve(todayFixture({ plan: { minutes: 0, steps: [] }, finished: sessionFixture({ status: "finished", current: null, summary }) }));
    renderWithClient(<TodayView />);
    expect(await screen.findByText("Practice: 5 of 7 right first time")).toBeTruthy();
    expect(screen.queryByText("0 phrases reviewed.")).toBeNull();
  });

  it("holds tonight's pattern on a skeleton, and leaves it out when the unit fails", async () => {
    const tense = { kind: "tense", minutes: 2, unit_id: "A2-T-01", title: "Past Simple", level: "A2", number: 1, unit_step: 1, step_key: "concept" } as const;
    const today = todayFixture({ plan: { minutes: 4, steps: [...todayFixture().plan.steps, tense] } });
    route("GET", { "/api/me": () => reply(me), "/api/meta/options": () => reply(optionsFixture), "/api/study/today": () => reply(today), "/api/tenses/units/{unit_id}": () => new Promise(() => undefined) });
    const { unmount } = renderWithClient(<TodayView />);
    const pattern = await screen.findByRole("region", { name: "Tonight’s pattern" });
    expect(within(pattern).getByRole("status")).toBeTruthy();
    unmount();

    route("GET", { "/api/me": () => reply(me), "/api/meta/options": () => reply(optionsFixture), "/api/study/today": () => reply(today), "/api/tenses/units/{unit_id}": () => failure(422) });
    renderWithClient(<TodayView />);
    await screen.findByRole("region", { name: "Tonight’s session" });
    await waitFor(() => expect(screen.queryByRole("region", { name: "Tonight’s pattern" })).toBeNull());
    expect(screen.getByRole("button", { name: "Start · about 4 min" })).toBeTruthy();
  });

  it("says done for tonight after a finished session (AC-01.4)", async () => {
    const summary = { minutes_spent: 3, right: 5, total: 6, topics: [], misses: [], tomorrow_due: 4, tense: null };
    serve(todayFixture({ plan: { minutes: 0, steps: [] }, finished: sessionFixture({ status: "finished", current: null, summary }) }));
    renderWithClient(<TodayView />);
    expect(await screen.findByRole("heading", { name: "Done for tonight" })).toBeTruthy();
    expect(screen.getByText("6 phrases reviewed.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "See summary" }).getAttribute("href")).toMatch(/^\/session\/done\/?$/);
  });

  it("lists the tense step and shows tonight's pattern from its unit (AC-01.2, AC-05.1)", async () => {
    const tense = { kind: "tense", minutes: 2, unit_id: "A2-T-01", title: "Past Simple", level: "A2", number: 1, unit_step: 1, step_key: "concept" } as const;
    route("GET", {
      "/api/me": () => reply(me),
      "/api/meta/options": () => reply(optionsFixture),
      "/api/study/today": () => reply(todayFixture({ plan: { minutes: 4, steps: [...todayFixture().plan.steps, tense] } })),
      "/api/tenses/units/{unit_id}": () => reply(tenseUnitFixture()),
    });
    renderWithClient(<TodayView />);
    const steps = await screen.findByRole("region", { name: "Tonight’s session" });
    expect(within(steps).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
      expect.stringContaining("Warm-up · 6 phrases"),
      expect.stringContaining("Step 1 of 4 · Concept"),
    ]);
    expect(within(steps).getByText("Past Simple")).toBeTruthy();
    const pattern = screen.getByRole("region", { name: "Tonight’s pattern" });
    expect(await within(pattern).findByText("Use the past simple for finished actions at a stated past time.")).toBeTruthy();
    expect(within(pattern).queryByText("Same news, two audiences")).toBeNull();
    expect(screen.getAllByRole("button", { name: "Start · about 4 min" })).toHaveLength(1);
  });

  it("skips a step kind it does not know", async () => {
    const tense = { kind: "messages", minutes: 4, count: 1, due: 0, fresh: 1, topics: [] } as unknown as Today["plan"]["steps"][number];
    serve(todayFixture({ plan: { minutes: 6, steps: [...todayFixture().plan.steps, tense] } }));
    renderWithClient(<TodayView />);
    expect(await screen.findByText("Warm-up · 6 phrases")).toBeTruthy();
    const steps = screen.getByRole("region", { name: "Tonight’s session" });
    expect(within(steps).getAllByRole("listitem")).toHaveLength(1);
  });

  it("lists the practice step with its set (AC-01.2)", async () => {
    const level = { kind: "practice", minutes: 4, set_id: "A2", set_kind: "level", level: "A2", questions: 7 } as const;
    serve(todayFixture({ plan: { minutes: 6, steps: [...todayFixture().plan.steps, level] } }));
    renderWithClient(<TodayView />);
    const steps = await screen.findByRole("region", { name: "Tonight’s session" });
    expect(within(steps).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
      expect.stringContaining("Warm-up · 6 phrases"),
      expect.stringContaining("Practice · 7 questionsA2 set"),
    ]);
  });

  it("names the missed set on the practice step", async () => {
    const missed = { kind: "practice", minutes: 2, set_id: "missed", set_kind: "missed", level: null, questions: 3 } as const;
    serve(todayFixture({ plan: { minutes: 4, steps: [...todayFixture().plan.steps, missed] } }));
    renderWithClient(<TodayView />);
    expect(await screen.findByText("Missed in practice")).toBeTruthy();
    expect(screen.getByText("Practice · 3 questions")).toBeTruthy();
  });

  it("shows skeleton rows, not a spinner, while Today loads (X9)", async () => {
    serve(async () => {
      await settle(50);
      return reply(todayFixture());
    });
    renderWithClient(<TodayView />);
    await waitFor(() => expect(document.querySelectorAll('[role="status"] > [aria-hidden="true"]')).toHaveLength(4));
    expect(screen.getAllByText("Loading…")).toHaveLength(1);
    expect(await screen.findByText("Warm-up · 6 phrases")).toBeTruthy();
  });

  it("refetches Today when there is nothing left to start, without an error (T4)", async () => {
    let today = todayFixture();
    serve(() => reply(today));
    route("POST", {
      "/api/study/sessions": () => {
        today = todayFixture({ plan: { minutes: 0, steps: [] } });
        return failure(409, { error: { code: "nothing_to_study" } });
      },
    });
    renderWithClient(<TodayView />);
    fireEvent.click(await screen.findByRole("button", { name: "Start · about 2 min" }));
    expect(await screen.findByRole("heading", { name: "Nothing due tonight" })).toBeTruthy();
    expect(screen.queryByText("We couldn't save that. Try again in a minute.")).toBeNull();
    expect(push).not.toHaveBeenCalled();
  });

  it("says so when starting fails on the server", async () => {
    serve(todayFixture());
    route("POST", { "/api/study/sessions": () => failure(500) });
    renderWithClient(<TodayView />);
    fireEvent.click(await screen.findByRole("button", { name: "Start · about 2 min" }));
    expect(await screen.findByText("We couldn't save that. Try again in a minute.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Start · about 2 min" })).toHaveProperty("disabled", false);
  });

  it("keeps the loaded Today when a background refetch fails", async () => {
    let calls = 0;
    serve(() => (++calls === 1 ? reply(todayFixture()) : failure(400)));
    const { client } = renderWithClient(<TodayView />);
    expect(await screen.findByText("Warm-up · 6 phrases")).toBeTruthy();
    await client.refetchQueries({ queryKey: ["study", "today"] });
    await settle(10);
    expect(screen.getByText("Warm-up · 6 phrases")).toBeTruthy();
    expect(screen.queryByText("We couldn't load this page")).toBeNull();
  });

  it("offers Retry when Today fails to load", async () => {
    serve(() => failure(500));
    renderWithClient(<TodayView />);
    expect(await screen.findByText("We couldn't load this page", {}, { timeout: 5000 })).toBeTruthy();
  });

  it("sends a learner who has not finished onboarding back to it", async () => {
    let onboarded = true;
    route("GET", {
      "/api/me": () => reply(meFixture({ onboarding: { step: 2, done: onboarded } })),
      "/api/study/today": () => {
        onboarded = false;
        return failure(403, { error: { code: "onboarding_required" } });
      },
    });
    renderWithClient(<TodayView />);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/onboarding/"));
  });
});
