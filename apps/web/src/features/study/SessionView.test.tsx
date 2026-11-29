import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import type { Review, StudySession, Today, WarmUp } from "@/platform/api/queries";
import { apiMock, failure, offline, reply, route } from "@/platform/apiMock";
import { cardFixture, meFixture, renderWithClient, secondCard, sessionFixture, todayFixture, warmUpFixture } from "@/platform/testing";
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
    expect(progressTexts()).toEqual(["2 / 2", "2 / 2"]);
    const [sent] = reviewsSent();
    expect(sent).toMatchObject({ card_id: cardFixture().id, rating: "good" });
    expect(sent?.id).toMatch(/^[0-9a-f-]{36}$/);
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

  it("keeps the rating buttons after a failed save and reuses the review id on retry", async () => {
    serve(() => reply(warmUpFixture()));
    let calls = 0;
    route("POST", { [REVIEWS]: () => (++calls === 1 ? offline() : reply(warmUpFixture([secondCard]))) });
    renderWithClient(<SessionView />);
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Hard\s*·\s*1 day$/ }));
    expect(await screen.findByText("We couldn’t save that. Try again.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /^Hard\s*·\s*1 day$/ }));
    await screen.findByText("ảnh chụp màn hình");
    const [first, second] = reviewsSent();
    expect(second?.id).toBe(first?.id);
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
    expect(screen.getByText("Updated on another device.")).toBeTruthy();
  });

  it("finishes the warm-up and opens Session done", async () => {
    serve(() => reply(warmUpFixture([])));
    const finished = sessionFixture({ status: "finished", current: null, summary: { minutes_spent: 3, right: 2, total: 2, topics: [], misses: [], tomorrow_due: 0 } });
    route("POST", { [COMPLETE]: () => reply(finished) });
    renderWithClient(<SessionView />);
    const heading = await screen.findByRole("heading", { name: "Warm-up done" });
    await waitFor(() => expect(document.activeElement).toBe(heading));
    const [bar, docked] = screen.getAllByRole("button", { name: "Finish" });
    expect(bar).toHaveProperty("disabled", false);
    fireEvent.click(docked ?? heading);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/session/done/"));
    expect(apiMock.POST).toHaveBeenCalledWith(COMPLETE, { params: { path: { session_id: sessionFixture().id, position: 1 } } });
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
    const tense = { position: 1, kind: "tense", status: "pending", minutes: 4, total: 1, done: 0 } as unknown as StudySession["steps"][number];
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
