import { QueryClientProvider, type QueryClient } from "@tanstack/react-query";
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import type { TensePath, TenseUnit } from "@/platform/api/queries";

type PathUnit = TensePath["units"][number];
import { apiMock, failure, reply, route } from "@/platform/apiMock";
import { chooseItem, meFixture, pathFixture, practiceAnswerFixture, renderWithClient, runFixture, tenseUnitFixture } from "@/platform/testing";
import { TensesView } from "@/features/tenses/TensesView";

const replace = vi.fn();
let search = new URLSearchParams();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace, push: vi.fn() }), useSearchParams: () => search }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

const me = meFixture({ onboarding: { step: 3, done: true } });
const UNIT = "/api/tenses/units/{unit_id}";
const ACK = "/api/tenses/units/{unit_id}/steps/{n}/complete";
const PRACTICE = "/api/tenses/units/{unit_id}/practice";
const ANSWERS = "/api/practice/runs/{run_id}/answers";

const steps = (done: number) => tenseUnitFixture().steps.map((step) => ({ ...step, done: step.n <= done }));

function serve(unit: () => TenseUnit, language: "vi" | "en" = "vi") {
  route("GET", {
    "/api/me": () => reply({ ...me, settings: { ...me.settings, explanation_lang: language } }),
    "/api/tenses/path": () => reply(pathFixture()),
    [UNIT]: () => reply(unit()),
  });
}

beforeEach(() => {
  replace.mockClear();
  search = new URLSearchParams();
});

describe("S05 Learn › Tenses", () => {
  it("shows the current unit, its steps, the path and the unlock rule (AC-05.1, AC-05.2)", async () => {
    serve(() => tenseUnitFixture());
    renderWithClient(<TensesView />);
    expect(await screen.findByRole("heading", { level: 1, name: "Past Simple" })).toBeTruthy();
    expect(screen.getByText("Unit 1 · A2 · step 1 of 4")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Tenses" }).getAttribute("aria-current")).toBe("page");
    expect(screen.getByText("Unit 2 opens when you score 80% or more in practice.")).toBeTruthy();
    expect(screen.getByText("Dùng cho việc đã xong tại thời điểm xác định.").getAttribute("lang")).toBe("vi");
    const path = screen.getByRole("complementary", { name: "Your path · 0 / 3 done" });
    expect(within(path).getAllByRole("link").map((link) => link.textContent)).toEqual(["1. Past SimpleIn progress · step 1 of 4"]);
    expect(within(path).getByText("2. Past Continuous")).toBeTruthy();
  });

  it("hides the Vietnamese gloss for an English-only learner (AC-10.6)", async () => {
    serve(() => tenseUnitFixture(), "en");
    renderWithClient(<TensesView />);
    await screen.findByRole("heading", { level: 1, name: "Past Simple" });
    expect(screen.queryByText("Dùng cho việc đã xong tại thời điểm xác định.")).toBeNull();
  });

  it("acknowledges the concept and moves focus to the examples step (X10)", async () => {
    let unit = tenseUnitFixture();
    serve(() => unit);
    route("POST", {
      [ACK]: () => {
        unit = tenseUnitFixture({ step: 2, steps: steps(1) });
        return reply(unit);
      },
    });
    renderWithClient(<TensesView />);
    fireEvent.click(await screen.findByRole("button", { name: "Continue" }));
    expect(await screen.findByText("Unit 1 · A2 · step 2 of 4")).toBeTruthy();
    await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("heading", { level: 1 })));
    expect(screen.getByRole("heading", { name: "Examples" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Common mistakes" })).toBeTruthy();
    expect(apiMock.POST).toHaveBeenCalledWith(ACK, { params: { path: { unit_id: "A2-T-01", n: 1 } } });
  });

  it("starts practice from the examples and opens the next unit on a pass (AC-05.2)", async () => {
    let unit = tenseUnitFixture({ step: 2, steps: steps(1) });
    const finished = runFixture({ total: 1, status: "passed", done: 1, right: 1, position: 1, item: null });
    serve(() => unit);
    route("POST", {
      [ACK]: () => {
        unit = tenseUnitFixture({ step: 3, steps: steps(2) });
        return reply(unit);
      },
      [PRACTICE]: () => reply(runFixture({ total: 1 }), 201),
      [ANSWERS]: () => {
        unit = tenseUnitFixture({
          step: 4,
          steps: steps(3),
          practice: { count: 3, passed: true, fails: 0, best: { right: 1, total: 1 }, run: null },
          unlock: { practice_ok: true, real_use_ok: false, next: { id: "A2-T-02", title: "Past Continuous" } },
        });
        return reply({ answer: practiceAnswerFixture(), run: finished });
      },
    });
    renderWithClient(<TensesView />);
    fireEvent.click(await screen.findByRole("button", { name: "Practise this · 3 questions" }));
    await waitFor(() => expect(document.activeElement?.textContent).toBe("We  the fix last night."));
    fireEvent.click(screen.getByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    fireEvent.click(await screen.findByRole("button", { name: "Finish" }));
    const score = await screen.findByRole("heading", { name: "1 of 1 right" });
    await waitFor(() => expect(document.activeElement).toBe(score));
    expect(screen.getByText("Unit 2 is open.")).toBeTruthy();
    expect(await screen.findByText("Practice passed. Real use: not yet. Try it in a real message.")).toBeTruthy();
    expect(apiMock.POST).toHaveBeenCalledWith(ANSWERS, expect.objectContaining({ body: expect.objectContaining({ item_id: chooseItem.id, answer: "shipped" }) }));
  });

  it("opens a unit named in the address only when it is not locked", async () => {
    search = new URLSearchParams("unit=A2-T-02");
    serve(() => tenseUnitFixture());
    renderWithClient(<TensesView />);
    await screen.findByRole("heading", { level: 1, name: "Past Simple" });
    expect(apiMock.GET.mock.calls.filter(([path]) => path === UNIT).map(([, init]) => init)).toEqual([{ params: { path: { unit_id: "A2-T-01" } } }]);
  });

  it("offers Retry when the path fails to load, and Retry loads it", async () => {
    let calls = 0;
    route("GET", {
      "/api/me": () => reply(me),
      "/api/tenses/path": () => (++calls === 1 ? failure(422) : reply(pathFixture())),
      [UNIT]: () => reply(tenseUnitFixture()),
    });
    renderWithClient(<TensesView />);
    fireEvent.click(await screen.findByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Past Simple" })).toBeTruthy();
  });
});

type World = { path: TensePath; units: Record<string, TenseUnit> };

const passed = { count: 1, passed: true, fails: 0, best: { right: 1, total: 1 }, run: null };
const opened: TenseUnit["unlock"] = { practice_ok: true, real_use_ok: false, next: { id: "A2-T-02", title: "Past Continuous" } };
const unitTwo = tenseUnitFixture({ id: "A2-T-02", number: 2, title: "Past Continuous" });

function pathWith(unitOne: PathUnit["state"], unitOneStep: PathUnit["step"], two: PathUnit["state"]): TensePath {
  const base = pathFixture();
  const current = unitOne === "current" ? "A2-T-01" : two === "current" ? "A2-T-02" : null;
  return pathFixture({
    current,
    done: unitOne === "done" ? 1 : 0,
    units: base.units.map((unit) => {
      if (unit.number === 1) return { ...unit, state: unitOne, step: unitOneStep };
      if (unit.number === 2) return { ...unit, state: two, step: two === "current" ? 1 : null };
      return unit;
    }),
  });
}

function serveWorld(world: World) {
  route("GET", {
    "/api/me": () => reply(me),
    "/api/tenses/path": () => reply(world.path),
    [UNIT]: (_path, init) => {
      const id = (init as { params: { path: { unit_id: string } } }).params.path.unit_id;
      return world.units[id] ? reply(world.units[id]) : failure(404, { error: { code: "unit_not_found" } });
    },
  });
}

function show(client: QueryClient) {
  return <QueryClientProvider client={client}>{<TensesView />}</QueryClientProvider>;
}

describe("S05 Learn › Tenses after a reload or a rereading", () => {
  it("resumes a pending comparison after a reload (D27)", async () => {
    const check = practiceAnswerFixture({ item_id: "A2-T-01-P03", outcome: "check", yours: "Yesterday we deployed it.", sentence: "Yesterday I deployed the new version." });
    const run = runFixture({ position: 2, done: 1, right: 1, item: { ...chooseItem, id: "A2-T-01-P03", type: "rewrite", options: [], prompt: "Yesterday I deploy the new version." }, pending: check });
    serve(() => tenseUnitFixture({ step: 3, steps: steps(2), practice: { count: 2, passed: false, fails: 0, best: null, run } }));
    renderWithClient(<TensesView />);
    expect(await screen.findByText("Compare with this answer")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Mine matches" })).toBeTruthy();
    expect(screen.getByRole("progressbar", { name: "Set progress" }).getAttribute("aria-valuetext")).toBe("2 / 2");
  });

  it("keeps the done kicker while rereading a step of a done unit (B4)", async () => {
    serve(() => tenseUnitFixture({ state: "done", step: null, steps: steps(4), practice: passed, unlock: opened }));
    renderWithClient(<TensesView />);
    expect(await screen.findByText("Unit 1 · A2 · done")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "2 Dev examples, done" }));
    expect(await screen.findByRole("heading", { name: "Common mistakes" })).toBeTruthy();
    expect(screen.getByText("Unit 1 · A2 · done")).toBeTruthy();
  });

  it("does not ask for 80% again when a passed unit is practised and failed (B3)", async () => {
    const failed = runFixture({ total: 1, status: "failed", done: 1, right: 0, item: null });
    serve(() => tenseUnitFixture({ state: "done", step: null, steps: steps(4), practice: passed, unlock: opened }));
    route("POST", {
      [PRACTICE]: () => reply(runFixture({ total: 1 }), 201),
      [ANSWERS]: () => reply({ answer: practiceAnswerFixture({ outcome: "wrong", yours: "ship" }), run: failed }),
    });
    renderWithClient(<TensesView />);
    fireEvent.click(await screen.findByRole("button", { name: "3 Guided practice, done" }));
    fireEvent.click(await screen.findByRole("button", { name: "Practise this · 1 question" }));
    fireEvent.click(await screen.findByRole("radio", { name: "ship" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    fireEvent.click(await screen.findByRole("button", { name: "Finish" }));
    expect(await screen.findByRole("heading", { name: "0 of 1 right" })).toBeTruthy();
    expect(screen.getByText("Your earlier pass still counts.")).toBeTruthy();
    expect(screen.queryByText("You need 80% to open the next unit.")).toBeNull();
  });

  it("shows the rule another way under a real heading after three fails (L5)", async () => {
    serve(() => tenseUnitFixture({ step: 3, steps: steps(2), practice: { count: 3, passed: false, fails: 3, best: { right: 1, total: 3 }, run: null } }));
    renderWithClient(<TensesView />);
    expect(await screen.findByRole("heading", { level: 2, name: "Let’s look at it another way" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Try again" })).toBeTruthy();
  });

  it("keeps the path while the next unit loads (PR #22)", async () => {
    search = new URLSearchParams("unit=A2-T-02");
    route("GET", {
      "/api/me": () => reply(me),
      "/api/tenses/path": () => reply(pathWith("done", null, "current")),
      [UNIT]: () => new Promise(() => undefined),
    });
    renderWithClient(<TensesView />);
    expect(await screen.findByRole("complementary", { name: "Your path · 1 / 3 done" })).toBeTruthy();
    expect(screen.queryByRole("heading", { level: 1 })).toBeNull();
  });
});

describe("S05 Learn › Tenses keeps the unit the learner is on (PR #22 H1, M2)", () => {
  it("shows the current unit again when Learn is opened after visiting another unit", async () => {
    const world: World = {
      path: pathWith("current", 4, "open"),
      units: { "A2-T-01": tenseUnitFixture({ step: 4, steps: steps(3), practice: passed, unlock: opened }), "A2-T-02": unitTwo },
    };
    serveWorld(world);
    route("POST", {
      [ACK]: () => {
        world.path = pathWith("done", null, "current");
        world.units["A2-T-01"] = tenseUnitFixture({ state: "done", step: null, steps: steps(4), practice: passed, unlock: opened });
        return reply(world.units["A2-T-01"]);
      },
    });
    const { client, rerender } = renderWithClient(<TensesView />);
    fireEvent.click(await screen.findByRole("button", { name: "Done" }));
    expect(await screen.findByText("Unit 1 · A2 · done")).toBeTruthy();
    await waitFor(() => expect(screen.getByRole("complementary", { name: "Your path · 1 / 3 done" })).toBeTruthy());
    expect(screen.getByRole("heading", { level: 1, name: "Past Simple" })).toBeTruthy();

    search = new URLSearchParams("unit=A2-T-02");
    rerender(show(client));
    expect(await screen.findByRole("heading", { level: 1, name: "Past Continuous" })).toBeTruthy();
    expect(screen.getByRole("complementary", { name: "Your path · 1 / 3 done" })).toBeTruthy();

    search = new URLSearchParams();
    rerender(show(client));
    expect(await screen.findByRole("heading", { level: 1, name: "Past Continuous" })).toBeTruthy();
    expect(screen.getByText("Unit 2 · A2 · step 1 of 4")).toBeTruthy();
  });

  it("keeps the result on screen when a locked unit in the address opens after a pass", async () => {
    search = new URLSearchParams("unit=A2-T-02");
    const world: World = { path: pathWith("current", 3, "locked"), units: { "A2-T-01": tenseUnitFixture({ step: 3, steps: steps(2) }), "A2-T-02": unitTwo } };
    serveWorld(world);
    const finished = runFixture({ total: 1, status: "passed", done: 1, right: 1, item: null });
    route("POST", {
      [PRACTICE]: () => reply(runFixture({ total: 1 }), 201),
      [ANSWERS]: () => {
        world.path = pathWith("current", 4, "open");
        world.units["A2-T-01"] = tenseUnitFixture({ step: 4, steps: steps(3), practice: passed, unlock: opened });
        return reply({ answer: practiceAnswerFixture(), run: finished });
      },
    });
    renderWithClient(<TensesView />);
    fireEvent.click(await screen.findByRole("button", { name: "Practise this · 3 questions" }));
    fireEvent.click(await screen.findByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    expect(await screen.findByRole("button", { name: "Finish" })).toBeTruthy();
    await waitFor(() => expect(screen.getByRole("complementary").textContent).toContain("2. Past ContinuousOpen"));
    expect(screen.getByRole("heading", { level: 1, name: "Past Simple" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Finish" }));
    expect(await screen.findByRole("heading", { name: "1 of 1 right" })).toBeTruthy();
    expect(screen.getByText("Unit 2 is open.")).toBeTruthy();
  });

  it("shows the done view after Done even when the address names an unknown unit", async () => {
    search = new URLSearchParams("unit=A2-T-99");
    const world: World = {
      path: pathWith("current", 4, "open"),
      units: { "A2-T-01": tenseUnitFixture({ step: 4, steps: steps(3), practice: passed, unlock: opened }), "A2-T-02": unitTwo },
    };
    serveWorld(world);
    route("POST", {
      [ACK]: () => {
        world.path = pathWith("done", null, "current");
        world.units["A2-T-01"] = tenseUnitFixture({ state: "done", step: null, steps: steps(4), practice: passed, unlock: opened });
        return reply(world.units["A2-T-01"]);
      },
    });
    renderWithClient(<TensesView />);
    fireEvent.click(await screen.findByRole("button", { name: "Done" }));
    expect(await screen.findByText("Unit 1 · A2 · done")).toBeTruthy();
    await waitFor(() => expect(screen.getByRole("complementary", { name: "Your path · 1 / 3 done" })).toBeTruthy());
    expect(screen.getByText("Unit 1 · A2 · done")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Continue" }).getAttribute("href")).toMatch(/\?unit=A2-T-02$/);
    expect(replace).toHaveBeenCalledWith("/learn/tenses/?unit=A2-T-01", { scroll: false });
  });

  it("falls back to the current unit when the pinned unit is gone or locked", async () => {
    search = new URLSearchParams("unit=A2-T-02");
    const world: World = { path: pathWith("current", 1, "open"), units: { "A2-T-01": tenseUnitFixture() } };
    serveWorld(world);
    renderWithClient(<TensesView />);
    expect(await screen.findByRole("heading", { level: 1, name: "Past Simple" })).toBeTruthy();
    expect(screen.queryByText("We couldn't load this page")).toBeNull();
  });

  it("offers Retry when the current unit itself is not found (PR #22 round 2)", async () => {
    serveWorld({ path: pathWith("current", 1, "open"), units: {} });
    renderWithClient(<TensesView />);
    expect(await screen.findByRole("button", { name: "Try again" })).toBeTruthy();
  });

  it("opens the first unit once an empty path gains units (PR #22 round 2)", async () => {
    const world: World = { path: pathFixture({ current: null, done: 0, units: [] }), units: { "A2-T-01": tenseUnitFixture() } };
    serveWorld(world);
    const { client } = renderWithClient(<TensesView />);
    await screen.findByRole("heading", { level: 1, name: "No tense units yet" });
    world.path = pathWith("current", 1, "open");
    await client.invalidateQueries();
    expect(await screen.findByRole("heading", { level: 1, name: "Past Simple" })).toBeTruthy();
  });

  it("falls back when the unit query answers 409 unit_locked", async () => {
    search = new URLSearchParams("unit=A2-T-02");
    let locked = true;
    route("GET", {
      "/api/me": () => reply(me),
      "/api/tenses/path": () => reply(locked ? pathWith("current", 1, "open") : pathWith("current", 1, "locked")),
      [UNIT]: (_path, init) => {
        const id = (init as { params: { path: { unit_id: string } } }).params.path.unit_id;
        if (id === "A2-T-02") {
          locked = false;
          return failure(409, { error: { code: "unit_locked" } });
        }
        return reply(tenseUnitFixture());
      },
    });
    renderWithClient(<TensesView />);
    expect(await screen.findByRole("heading", { level: 1, name: "Past Simple" })).toBeTruthy();
    expect(screen.queryByText("We couldn't load this page")).toBeNull();
  });
});
