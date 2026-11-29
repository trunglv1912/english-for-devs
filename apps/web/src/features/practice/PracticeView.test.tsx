import { QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import type { Answer, PracticeRun, PracticeSets } from "@/platform/api/queries";
import { apiMock, failure, reply, route } from "@/platform/apiMock";
import { meFixture, practiceAnswerFixture, practiceSetFixture, practiceSetsFixture, renderWithClient, runFixture } from "@/platform/testing";
import { PracticeView } from "@/features/practice/PracticeView";

let search = new URLSearchParams();
const replace = vi.fn((href: string) => {
  search = new URLSearchParams(href.split("?")[1] ?? "");
});
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace, push: vi.fn() }), useSearchParams: () => search }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

const me = meFixture({ onboarding: { step: 3, done: true } });
const START = "/api/practice/sets/{set_id}/runs";
const ANSWERS = "/api/practice/runs/{run_id}/answers";

function serve(sets: PracticeSets = practiceSetsFixture()) {
  route("GET", { "/api/me": () => reply(me), "/api/practice/sets": () => reply(sets) });
}

function startedSets(): string[] {
  return apiMock.POST.mock.calls.filter(([path]) => path === START).map(([, init]) => (init as { params: { path: { set_id: string } } }).params.path.set_id);
}

const setRun = (overrides: Partial<PracticeRun> = {}) => runFixture({ kind: "set", ref: "A2", total: 7, ...overrides });

beforeEach(() => {
  search = new URLSearchParams();
  replace.mockClear();
  let n = 0;
  vi.spyOn(crypto, "randomUUID").mockImplementation(() => `00000000-0000-4000-8000-00000000000${++n}` as `${string}-${string}-${string}-${string}-${string}`);
});

describe("S15 Learn › Practice sets", () => {
  it("lists the missed set first, then one set per level with real counts and skills (AC-11.1, AC-11.2)", async () => {
    const run = { id: "00000000-0000-4000-8000-0000000000e1", position: 3, total: 10 };
    serve(practiceSetsFixture({ sets: [practiceSetFixture({ id: "A1", level: "A1" }), practiceSetFixture({ run }), practiceSetFixture({ id: "C1", level: "C1", questions: 7 })] }));
    renderWithClient(<PracticeView />);
    expect(await screen.findByRole("heading", { level: 1, name: "Practice" })).toBeTruthy();
    expect(screen.getByRole("link", { current: "page", name: "Practice" })).toBeTruthy();
    const missed = screen.getByRole("link", { name: /^Missed in practice/ });
    expect(missed.getAttribute("href")).toMatch(/\/learn\/practice\/?\?set=missed$/);
    expect(missed.textContent).toContain("3 due");
    expect(missed.textContent).toContain("About 2 min.");
    const rows = within(screen.getByRole("region", { name: "Level sets" })).getAllByRole("link");
    expect(rows.map((row) => row.textContent)).toEqual(["A1 setTenses · Patterns10 Qs", "A2 setTenses · PatternsResume · 3 / 10", "C1 setTenses · Patterns7 Qs"]);
    expect(screen.getByRole("link", { name: "Start · 3 from your misses" }).getAttribute("href")).toMatch(/\/learn\/practice\/?\?set=missed$/);
    expect(startedSets()).toEqual([]);
  });

  it("shows the empty misses line and starts the first set when nothing was missed", async () => {
    const sets = practiceSetsFixture();
    serve({ ...sets, missed: { ...sets.missed, questions: 0 } });
    renderWithClient(<PracticeView />);
    expect(await screen.findByText("No misses to practise. A question you get wrong shows up here.")).toBeTruthy();
    expect(screen.queryByRole("link", { name: /^Missed in practice/ })).toBeNull();
    expect(screen.getByRole("link", { name: "Start · A1 set" }).getAttribute("href")).toMatch(/\/learn\/practice\/?\?set=A1$/);
  });

  it("says Resume on the missed card and its action while its run is open", async () => {
    const run = { id: "00000000-0000-4000-8000-0000000000e2", position: 2, total: 3 };
    const sets = practiceSetsFixture();
    serve({ ...sets, missed: { ...sets.missed, run } });
    renderWithClient(<PracticeView />);
    const missed = await screen.findByRole("link", { name: /^Missed in practice/ });
    expect(missed.textContent).toContain("Resume · 2 / 3");
    expect(missed.textContent).not.toContain("3 due");
    expect(screen.getByRole("link", { name: "Resume · Missed in practice" })).toBeTruthy();
  });

  it("says when there are no sets at all, with no Start", async () => {
    const sets = practiceSetsFixture();
    serve({ missed: { ...sets.missed, questions: 0 }, sets: [] });
    renderWithClient(<PracticeView />);
    expect(await screen.findByText("No practice sets yet.")).toBeTruthy();
    expect(screen.queryByRole("link", { name: /^Start/ })).toBeNull();
  });

  it("offers Retry when the sets fail to load", async () => {
    let calls = 0;
    route("GET", { "/api/me": () => reply(me), "/api/practice/sets": () => (++calls === 1 ? failure(422) : reply(practiceSetsFixture())) });
    renderWithClient(<PracticeView />);
    fireEvent.click(await screen.findByRole("button", { name: "Try again" }));
    expect(await screen.findByText("Level sets")).toBeTruthy();
  });
});

describe("S15 running a set", () => {
  it("starts the set in the address and heads the card with its name and position (AC-11.5)", async () => {
    search = new URLSearchParams("set=A2");
    serve();
    route("POST", { [START]: () => reply(setRun({ position: 2, done: 1 })) });
    renderWithClient(<PracticeView />);
    const progress = await screen.findByRole("progressbar", { name: "Set progress" });
    expect(progress.getAttribute("aria-valuetext")).toBe("A2 set · 2 / 7");
    expect(startedSets()).toEqual(["A2"]);
  });

  it("marks a returned question with a line and its own count (AC-11.4)", async () => {
    search = new URLSearchParams("set=A2");
    serve();
    route("POST", { [START]: () => reply(setRun({ position: 7, done: 7, returned: { position: 1, total: 2 } })) });
    renderWithClient(<PracticeView />);
    expect(await screen.findByText("You missed this one earlier. Try it again.")).toBeTruthy();
    const progress = screen.getByRole("progressbar", { name: "Set progress" });
    expect(progress.getAttribute("aria-valuetext")).toBe("Again 1 / 2");
    expect(progress.getAttribute("aria-valuenow")).toBe("7");
  });

  it("ends as done with the first-try score, how many came back and the misses (AC-11.4)", async () => {
    search = new URLSearchParams("set=A2");
    serve();
    const last = setRun({ position: 7, done: 7, right: 5, returned: { position: 2, total: 2 } });
    const done = setRun({ status: "done", position: 7, done: 7, right: 5, item: null, returned: null });
    route("POST", { [START]: () => reply(last), [ANSWERS]: () => reply({ answer: practiceAnswerFixture(), run: done }) });
    renderWithClient(<PracticeView />);
    fireEvent.click(await screen.findByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    fireEvent.click(await screen.findByRole("button", { name: "Finish" }));
    const heading = await screen.findByRole("heading", { name: "Set done" });
    await waitFor(() => expect(document.activeElement).toBe(heading));
    expect(screen.getByText("5 of 7 right first time")).toBeTruthy();
    expect(apiMock.POST.mock.calls.filter(([path]) => path === ANSWERS).map(([, init]) => (init as { body: Answer }).body.attempt_no)).toEqual([2]);
    expect(screen.getByText("2 came back")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Practise the 3 misses now" }).getAttribute("href")).toMatch(/\/learn\/practice\/?\?set=missed$/);
    expect(replace).toHaveBeenCalledWith("/learn/practice/", { scroll: false });
  });

  it("drops the set from the address when it ends, so a reload lands on the list, and Back to sets clears the result", async () => {
    search = new URLSearchParams("set=A2");
    serve();
    const last = setRun({ position: 7, done: 6, right: 6 });
    const done = setRun({ status: "done", position: 7, done: 7, right: 7, item: null });
    route("POST", { [START]: () => reply(last), [ANSWERS]: () => reply({ answer: practiceAnswerFixture(), run: done }) });
    const view = renderWithClient(<PracticeView />);
    fireEvent.click(await screen.findByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    fireEvent.click(await screen.findByRole("button", { name: "Finish" }));
    expect(replace).toHaveBeenCalledWith("/learn/practice/", { scroll: false });
    view.rerender(<QueryClientProvider client={view.client}><PracticeView /></QueryClientProvider>);
    expect(await screen.findByText("7 of 7 right first time")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Back to sets" }));
    expect(await screen.findByRole("link", { name: "Start · 3 from your misses" })).toBeTruthy();
    expect(startedSets()).toEqual(["A2"]);
  });

  it("says there is nothing to practise when the missed set is empty", async () => {
    search = new URLSearchParams("set=missed");
    serve();
    route("POST", { [START]: () => failure(409, { error: { code: "nothing_to_practise" } }) });
    renderWithClient(<PracticeView />);
    expect(await screen.findByText("No misses to practise. A question you get wrong shows up here.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
  });

  it("offers Retry when a set cannot start", async () => {
    search = new URLSearchParams("set=A2");
    serve();
    let calls = 0;
    route("POST", { [START]: () => (++calls === 1 ? failure(422) : reply(setRun())) });
    renderWithClient(<PracticeView />);
    expect(await screen.findByText("We couldn’t start that set. Try again.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("radio", { name: "shipped" })).toBeTruthy();
  });

  it("treats an unknown set like nothing to practise, with no Retry", async () => {
    search = new URLSearchParams("set=Z9");
    serve();
    route("POST", { [START]: () => failure(404, { error: { code: "not_found" } }) });
    renderWithClient(<PracticeView />);
    expect(await screen.findByText("That set isn’t available. Pick another one.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.getByRole("link", { name: "Back to sets" }).getAttribute("href")).toMatch(/^\/learn\/practice\/?$/);
  });

  it("clears the answer and moves focus when the one question comes back (AC-11.4)", async () => {
    search = new URLSearchParams("set=A2");
    serve();
    const back = setRun({ total: 1, done: 1, returned: { position: 1, total: 1 } });
    const wrong = practiceAnswerFixture({ outcome: "wrong", yours: "ship" });
    route("POST", { [START]: () => reply(setRun({ total: 1 })), [ANSWERS]: () => reply({ answer: wrong, run: back }) });
    renderWithClient(<PracticeView />);
    fireEvent.click(await screen.findByRole("radio", { name: "ship" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    fireEvent.click(await screen.findByRole("button", { name: "Next" }));
    expect(await screen.findByText("You missed this one earlier. Try it again.")).toBeTruthy();
    expect(screen.getAllByRole("radio").map((radio) => (radio as HTMLInputElement).checked)).toEqual([false, false, false]);
    expect((screen.getByRole("button", { name: "Check" }) as HTMLButtonElement).disabled).toBe(true);
    await waitFor(() => expect(document.activeElement?.textContent).toContain("the fix last night."));
    fireEvent.click(screen.getByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    await waitFor(() => expect(apiMock.POST.mock.calls.filter(([path]) => path === ANSWERS).map(([, init]) => (init as { body: Answer }).body.attempt_no)).toEqual([1, 2]));
  });

  it("does not start a new run when the run ended in another tab (X6)", async () => {
    search = new URLSearchParams("set=A2");
    serve();
    route("GET", {
      "/api/me": () => reply(me),
      "/api/practice/sets": () => reply(practiceSetsFixture()),
      "/api/practice/runs/{run_id}": () => reply(setRun({ status: "done", position: 7, done: 7, right: 6, item: null })),
    });
    route("POST", { [START]: () => reply(setRun()), [ANSWERS]: () => failure(409, { error: { code: "run_not_active" } }) });
    renderWithClient(<PracticeView />);
    fireEvent.click(await screen.findByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    fireEvent.click(await screen.findByRole("button", { name: "Finish" }));
    expect(await screen.findByRole("heading", { name: "Set done" })).toBeTruthy();
    expect(startedSets()).toEqual(["A2"]);
  });

  it("moves the list row with the card, not ahead of it during feedback", async () => {
    search = new URLSearchParams("set=A2");
    const run = { id: "00000000-0000-4000-8000-0000000000d1", position: 1, total: 7 };
    serve(practiceSetsFixture({ sets: [practiceSetFixture({ run })] }));
    route("POST", { [START]: () => reply(setRun()), [ANSWERS]: () => reply({ answer: practiceAnswerFixture(), run: setRun({ position: 2, done: 1, right: 1 }) }) });
    renderWithClient(<PracticeView />);
    const row = () => within(screen.getByRole("region", { name: "Level sets" })).getByRole("link");
    fireEvent.click(await screen.findByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    await screen.findByRole("button", { name: "Next" });
    expect(row().textContent).toContain("Resume · 1 / 7");
    expect(screen.getByRole("progressbar", { name: "Set progress" }).getAttribute("aria-valuetext")).toBe("A2 set · 1 / 7");
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    await waitFor(() => expect(row().textContent).toContain("Resume · 2 / 7"));
    expect(screen.getByRole("progressbar", { name: "Set progress" }).getAttribute("aria-valuetext")).toBe("A2 set · 2 / 7");
  });

  it("refetches the run when another device answered first (X6)", async () => {
    search = new URLSearchParams("set=A2");
    serve();
    route("GET", {
      "/api/me": () => reply(me),
      "/api/practice/sets": () => reply(practiceSetsFixture()),
      "/api/practice/runs/{run_id}": () => reply(setRun({ position: 2, done: 1 })),
    });
    route("POST", { [START]: () => reply(setRun()), [ANSWERS]: () => failure(409, { error: { code: "item_not_in_run" } }) });
    renderWithClient(<PracticeView />);
    fireEvent.click(await screen.findByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    expect(await screen.findByText("Updated on another device.")).toBeTruthy();
    expect(apiMock.POST.mock.calls.filter(([path]) => path === ANSWERS).map(([, init]) => (init as { body: Answer }).body.attempt_no)).toEqual([1]);
    await waitFor(() => expect(screen.getByRole("progressbar", { name: "Set progress" }).getAttribute("aria-valuetext")).toBe("A2 set · 2 / 7"));
  });
});
