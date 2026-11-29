import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import type { TenseUnit } from "@/platform/api/queries";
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
    fireEvent.click(await screen.findByRole("radio", { name: "shipped" }));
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

  it("offers Retry when the path fails to load", async () => {
    route("GET", { "/api/me": () => reply(me), "/api/tenses/path": () => failure(422) });
    renderWithClient(<TensesView />);
    expect(await screen.findByText("We couldn't load this page")).toBeTruthy();
  });
});
