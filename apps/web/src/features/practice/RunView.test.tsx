import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import type { Answer, PracticeRun } from "@/platform/api/queries";
import { apiMock, failure, reply, route } from "@/platform/apiMock";
import { chooseItem, practiceAnswerFixture, renderWithClient, rewriteItem, runFixture } from "@/platform/testing";
import { RunView } from "@/features/practice/RunView";

vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

const ANSWERS = "/api/practice/runs/{run_id}/answers";
const SELF_CHECK = "/api/practice/runs/{run_id}/answers/{answer_id}/self-check";

function sentAnswers(): Answer[] {
  return apiMock.POST.mock.calls.filter(([path]) => path === ANSWERS).map(([, init]) => (init as { body: Answer }).body);
}

const afterFirst = runFixture({ done: 1, right: 1, position: 2, item: rewriteItem });

beforeEach(() => {
  let n = 0;
  vi.spyOn(crypto, "randomUUID").mockImplementation(() => `00000000-0000-4000-8000-00000000000${++n}` as `${string}-${string}-${string}-${string}-${string}`);
});

describe("S05 guided practice run", () => {
  it("checks an answer, focuses the feedback, then moves focus to the next prompt (X10, AC-05.1)", async () => {
    route("POST", { [ANSWERS]: () => reply({ answer: practiceAnswerFixture(), run: afterFirst }) });
    renderWithClient(<RunView run={runFixture()} aboveTabs={false} onFinish={vi.fn()} />);
    expect(screen.getByRole("progressbar", { name: "Set progress" }).getAttribute("aria-valuetext")).toBe("1 / 2");
    expect(screen.getByRole("button", { name: "Check" })).toHaveProperty("disabled", true);
    fireEvent.click(screen.getByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));

    await waitFor(() => expect(document.activeElement?.getAttribute("role")).toBe("status"));
    expect(document.activeElement?.textContent).toContain("Right");
    expect(sentAnswers()).toEqual([{ id: "00000000-0000-4000-8000-000000000001", item_id: chooseItem.id, answer: "shipped" }]);
    expect(screen.getByRole("progressbar", { name: "Set progress" }).getAttribute("aria-valuetext")).toBe("1 / 2");

    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    const prompt = await screen.findByText("Yesterday I deploy the new version.");
    await waitFor(() => expect(document.activeElement).toBe(prompt));
    expect(screen.getByRole("progressbar", { name: "Set progress" }).getAttribute("aria-valuetext")).toBe("2 / 2");
  });

  it("shows what was typed, the rule and the Vietnamese why for a wrong answer", async () => {
    const wrong = practiceAnswerFixture({ outcome: "wrong", yours: "ship" });
    route("POST", { [ANSWERS]: () => reply({ answer: wrong, run: afterFirst }) });
    renderWithClient(<RunView run={runFixture()} aboveTabs={false} onFinish={vi.fn()} />);
    fireEvent.click(screen.getByRole("radio", { name: "ship" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    await waitFor(() => expect(document.activeElement?.textContent).toContain("Not quite"));
    const feedback = document.activeElement as HTMLElement;
    expect(feedback.textContent).toContain("You wrote: ship");
    expect(feedback.textContent).toContain("Key rule: Use the past simple for finished actions.");
    expect(feedback.querySelector('[lang="vi"]')?.textContent).toBe("Có last night → dùng quá khứ.");
  });

  it("keeps the answer id after a lost save and resends it (X6)", async () => {
    let calls = 0;
    route("POST", { [ANSWERS]: () => (++calls === 1 ? failure(503) : reply({ answer: practiceAnswerFixture(), run: afterFirst })) });
    renderWithClient(<RunView run={runFixture()} aboveTabs={false} onFinish={vi.fn()} />);
    fireEvent.click(screen.getByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    expect(await screen.findByText("We couldn’t save that. Try again.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    await waitFor(() => expect(document.activeElement?.textContent).toContain("Right"));
    const ids = sentAnswers().map((answer) => answer.id);
    expect(ids).toHaveLength(2);
    expect(ids[0]).toBe(ids[1]);
  });

  it("says the run moved on elsewhere on a 409 and takes a new id next time", async () => {
    route("POST", { [ANSWERS]: () => failure(409, { error: { code: "conflict" } }) });
    renderWithClient(<RunView run={runFixture()} aboveTabs={false} onFinish={vi.fn()} />);
    fireEvent.click(screen.getByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    expect(await screen.findByText("Updated on another device.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    await waitFor(() => expect(sentAnswers()).toHaveLength(2));
    const [first, second] = sentAnswers();
    expect(first?.id).not.toBe(second?.id);
  });

  it("compares a free rewrite with the sample and lets the learner mark it (D27)", async () => {
    const check = practiceAnswerFixture({ id: "00000000-0000-4000-8000-0000000000b2", item_id: rewriteItem.id, outcome: "check", yours: "Yesterday we deployed it.", sentence: "Yesterday I deployed the new version." });
    const pending = runFixture({ done: 1, right: 1, position: 2, item: rewriteItem, pending: check });
    const finished: PracticeRun = { ...pending, status: "passed", done: 2, right: 2, item: null, pending: null };
    route("POST", { [SELF_CHECK]: () => reply({ answer: { ...check, outcome: "right" }, run: finished }) });
    const onFinish = vi.fn();
    renderWithClient(<RunView run={pending} aboveTabs={false} onFinish={onFinish} />);

    expect(screen.getByText("Compare with this answer")).toBeTruthy();
    expect(screen.getByText("You wrote: Yesterday we deployed it.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Check" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Mine matches" }));
    await waitFor(() => expect(document.activeElement?.textContent).toContain("Right"));
    const [, init] = apiMock.POST.mock.calls.find(([path]) => path === SELF_CHECK) ?? [];
    expect(init).toMatchObject({ body: { right: true }, params: { path: { answer_id: check.id } } });

    fireEvent.click(screen.getByRole("button", { name: "Finish" }));
    expect(onFinish).toHaveBeenCalledWith(finished, 0);
  });

  it("focuses the first prompt when the run starts, but the pending comparison when it resumes (PR #22 M1)", async () => {
    const { unmount } = renderWithClient(<RunView run={runFixture()} aboveTabs={false} onFinish={vi.fn()} />);
    await waitFor(() => expect(document.activeElement?.textContent).toBe("We  the fix last night."));
    unmount();

    const check = practiceAnswerFixture({ item_id: rewriteItem.id, outcome: "check", yours: "Yesterday we deployed it.", sentence: "Yesterday I deployed the new version." });
    renderWithClient(<RunView run={runFixture({ position: 2, item: rewriteItem, pending: check })} aboveTabs={false} onFinish={vi.fn()} />);
    await waitFor(() => expect(document.activeElement?.textContent).toContain("Compare with this answer"));
  });

  it("moves focus to the prompt after Not yet on a resumed comparison when the same question comes back", async () => {
    const check = practiceAnswerFixture({ item_id: rewriteItem.id, outcome: "check", yours: "Yesterday we deployed it.", sentence: "Yesterday I deployed the new version." });
    const pending = runFixture({ kind: "set", ref: "A2", total: 1, item: rewriteItem, pending: check });
    const back: PracticeRun = { ...pending, done: 1, pending: null, returned: { position: 1, total: 1 } };
    route("POST", { [SELF_CHECK]: () => reply({ answer: { ...check, outcome: "wrong" }, run: back }) });
    renderWithClient(<RunView run={pending} aboveTabs={false} onFinish={vi.fn()} />);
    fireEvent.click(screen.getByRole("button", { name: "Not yet" }));
    fireEvent.click(await screen.findByRole("button", { name: "Next" }));
    expect(await screen.findByText("You missed this one earlier. Try it again.")).toBeTruthy();
    await waitFor(() => expect(document.activeElement?.textContent).toBe(rewriteItem.prompt));
    expect(screen.getByRole("textbox")).toHaveProperty("value", "");
  });

  it("keeps the comparison and says so when the self-check fails to save or is stale", async () => {
    const check = practiceAnswerFixture({ item_id: rewriteItem.id, outcome: "check", yours: "Yesterday we deployed it.", sentence: "Yesterday I deployed the new version." });
    let calls = 0;
    route("POST", { [SELF_CHECK]: () => (++calls === 1 ? failure(503) : failure(409, { error: { code: "conflict" } })) });
    renderWithClient(<RunView run={runFixture({ position: 2, item: rewriteItem, pending: check })} aboveTabs={false} onFinish={vi.fn()} />);
    fireEvent.click(screen.getByRole("button", { name: "Mine matches" }));
    expect(await screen.findByText("We couldn’t save that. Try again.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Not yet" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Not yet" }));
    expect(await screen.findByText("Updated on another device.")).toBeTruthy();
    expect(screen.queryByText("We couldn’t save that. Try again.")).toBeNull();
  });

  it("fills the gap with the right words after a wrong answer, and keeps the learner's text in the feedback (B5)", async () => {
    const fill = { ...chooseItem, id: "A2-T-01-P02", type: "fill" as const, prompt: "Yesterday I ___ (write) the tests.", options: [] };
    const wrong = practiceAnswerFixture({ item_id: fill.id, outcome: "wrong", yours: "writed", sentence: "Yesterday I wrote the tests." });
    route("POST", { [ANSWERS]: () => reply({ answer: wrong, run: afterFirst }) });
    const onShown = vi.fn();
    renderWithClient(<RunView run={runFixture({ item: fill })} aboveTabs={false} onFinish={vi.fn()} onShown={onShown} />);
    fireEvent.change(screen.getByLabelText("Type the missing words"), { target: { value: "writed" } });
    expect(screen.getByText("writed", { selector: "span" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    await waitFor(() => expect(document.activeElement?.textContent).toContain("Not quite"));
    expect(screen.getByText("wrote", { selector: "span" })).toBeTruthy();
    expect(screen.getByText("You wrote: writed")).toBeTruthy();
    expect(onShown).toHaveBeenLastCalledWith(1);
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(onShown).toHaveBeenLastCalledWith(null);
  });

  it("names the last button as asked, so a session does not show two Finish buttons", async () => {
    const last = runFixture({ total: 1 });
    route("POST", { [ANSWERS]: () => reply({ answer: practiceAnswerFixture(), run: { ...last, status: "passed", done: 1, right: 1, item: null } }) });
    renderWithClient(<RunView run={last} aboveTabs={false} lastLabel="practice.card.seeResult" onFinish={vi.fn()} />);
    fireEvent.click(screen.getByRole("radio", { name: "shipped" }));
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    expect(await screen.findByRole("button", { name: "See result" })).toBeTruthy();
  });
});
