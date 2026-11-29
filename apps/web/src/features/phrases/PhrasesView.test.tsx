import { QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import type { PhraseLibrary, Review, ReviewQueue } from "@/platform/api/queries";
import { apiMock, failure, reply, route, settle } from "@/platform/apiMock";
import { cardFixture, libraryFixture, libraryWordFixture, meFixture, newWord, pausedWord, queueFixture, renderWithClient, secondCard } from "@/platform/testing";
import { PhrasesView } from "@/features/phrases/PhrasesView";

const replace = vi.fn();
let search = new URLSearchParams();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace, push: vi.fn() }), useSearchParams: () => search }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

const me = meFixture({ onboarding: { step: 3, done: true } });
const RATINGS = "/api/phrases/review/ratings";
const RESUME = "/api/phrases/cards/{card_id}/resume";

type Init = { params?: { query?: { topic?: string } }; body?: unknown };

function serve(library: () => PhraseLibrary, queue: (topic?: string) => ReviewQueue = () => queueFixture()) {
  route("GET", {
    "/api/me": () => reply(me),
    "/api/phrases/library": () => reply(library()),
    "/api/phrases/review": (_path, init) => reply(queue((init as Init | undefined)?.params?.query?.topic)),
  });
}

function open(params = "") {
  search = new URLSearchParams(params);
  const rendered = renderWithClient(<PhrasesView />);
  const navigate = (next: string) => {
    search = new URLSearchParams(next);
    rendered.rerender(
      <QueryClientProvider client={rendered.client}>
        <PhrasesView />
      </QueryClientProvider>,
    );
  };
  return { ...rendered, navigate };
}

async function wordCards(): Promise<HTMLElement[]> {
  return within(await screen.findByRole("tabpanel")).findAllByRole("listitem");
}

function ratingsSent(): { body: Review; topic?: string }[] {
  return apiMock.POST.mock.calls.filter(([path]) => path === RATINGS).map(([, init]) => ({ body: (init as Init).body as Review, topic: (init as Init).params?.query?.topic }));
}

beforeEach(() => {
  replace.mockClear();
  search = new URLSearchParams();
});

describe("S06 Learn › Phrases", () => {
  it("opens in Review when something is due, with the count line, the switch and the topic chips (AC-04.4, AC-04.3)", async () => {
    serve(() => libraryFixture());
    open();
    expect(await screen.findByRole("heading", { level: 1, name: "Phrases" })).toBeTruthy();
    expect(screen.getByText("3 words · 2 started")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Phrases" }).getAttribute("aria-current")).toBe("page");
    const tabs = screen.getByRole("tablist", { name: "Mode" });
    expect(within(tabs).getAllByRole("tab").map((tab) => [tab.textContent, tab.getAttribute("aria-selected")])).toEqual([
      ["Review 1", "true"],
      ["Library", "false"],
    ]);
    const chips = screen.getByRole("group", { name: "Topic" });
    expect(within(chips).getAllByRole("button").map((chip) => [chip.textContent, chip.getAttribute("aria-pressed")])).toEqual([
      ["All topics", "true"],
      ["Bugs and testing", "false"],
      ["Meetings", "false"],
    ]);
    expect(await screen.findByText("1 left · Bugs and testing")).toBeTruthy();
    expect(screen.getByRole("tabpanel", { name: "Review 1" })).toBeTruthy();
    expect(screen.queryByRole("progressbar")).toBeNull();
  });

  it("opens in Library when nothing is due", async () => {
    serve(() => libraryFixture({ due: 0, topics: [{ name: "Bugs and testing", words: 2, due: 0 }] }));
    open();
    expect(await screen.findByRole("tab", { name: "Library", selected: true })).toBeTruthy();
    expect(screen.getByRole("tab", { name: "Review 0" })).toBeTruthy();
  });

  it("puts mode and topic in the address and moves between tabs with the arrow keys (X10)", async () => {
    serve(() => libraryFixture());
    open();
    fireEvent.click(await screen.findByRole("button", { name: "Meetings" }));
    expect(replace).toHaveBeenLastCalledWith("/learn/phrases/?mode=review&topic=Meetings", { scroll: false });
    const review = screen.getByRole("tab", { name: "Review 1" });
    fireEvent.keyDown(review, { key: "ArrowRight" });
    expect(replace).toHaveBeenLastCalledWith("/learn/phrases/?mode=library", { scroll: false });
  });

  it("keeps focus on the tab when the arrow keys open Review and its first card loads (X10)", async () => {
    serve(() => libraryFixture());
    const { navigate } = open("mode=library");
    const library = await screen.findByRole("tab", { name: "Library", selected: true });
    library.focus();
    fireEvent.keyDown(library, { key: "ArrowLeft" });
    expect(replace).toHaveBeenLastCalledWith("/learn/phrases/?mode=review", { scroll: false });
    navigate("mode=review");
    expect(await screen.findByText("1 left · Bugs and testing")).toBeTruthy();
    await settle(50);
    expect(document.activeElement).toBe(screen.getByRole("tab", { name: "Review 1" }));
  });

  it("keeps focus on a topic chip when that topic's queue loads, and on page open", async () => {
    serve(
      () => libraryFixture(),
      (topic) => queueFixture({ topic: topic ?? null, cards: [topic === "Meetings" ? secondCard : cardFixture({ seen: 3 })] }),
    );
    const { navigate } = open("mode=review");
    expect(await screen.findByText("1 left · Bugs and testing")).toBeTruthy();
    await settle(50);
    expect(document.activeElement).toBe(document.body);
    const chip = screen.getByRole("button", { name: "Meetings" });
    chip.focus();
    fireEvent.click(chip);
    navigate("mode=review&topic=Meetings");
    expect(await screen.findByText("ảnh chụp màn hình")).toBeTruthy();
    await settle(50);
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Meetings", pressed: true }));
  });

  it("rates outside the session with the interval of every rating, Again included (AC-04.3, D81)", async () => {
    serve(() => libraryFixture());
    route("POST", { [RATINGS]: () => reply(queueFixture({ due: 1, cards: [secondCard] })) });
    open();
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    const group = screen.getByRole("group", { name: "How well did you know it? Next review:" });
    expect([...group.querySelectorAll("button")].map((button) => button.textContent)).toEqual(["Again · 1 day", "Hard · 1 day", "Good · 2 days", "Easy · 8 days"]);
    fireEvent.click(screen.getByRole("button", { name: /^Good\s*·\s*2 days$/ }));
    const prompt = await screen.findByText("ảnh chụp màn hình");
    await waitFor(() => expect(document.activeElement).toBe(prompt));
    expect(ratingsSent()).toEqual([{ body: { id: expect.any(String), card_id: cardFixture().id, rating: "good" }, topic: undefined }]);
  });

  it("sends the chosen topic with the queue and the rating (AC-04.4)", async () => {
    serve(
      () => libraryFixture(),
      (topic) => queueFixture({ topic: topic ?? null }),
    );
    route("POST", { [RATINGS]: () => reply(queueFixture({ topic: "Bugs and testing", due: 0, cards: [], next_due_days: 2 })) });
    open("mode=review&topic=Bugs+and+testing");
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Easy/ }));
    const done = await screen.findByText("All caught up.");
    await waitFor(() => expect(document.activeElement).toBe(done));
    expect(screen.getByText("Next review in 2 days")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Browse the library" }).getAttribute("href")).toMatch(/^\/learn\/phrases\/?\?mode=library&topic=Bugs\+and\+testing$/);
    expect(ratingsSent().map((sent) => sent.topic)).toEqual(["Bugs and testing"]);
  });

  it("shows the leech notice in place of the next card and goes on after Continue (L7, BR-33)", async () => {
    serve(() => libraryFixture());
    route("POST", { [RATINGS]: () => reply(queueFixture({ cards: [secondCard], paused: { card_id: cardFixture().id, term: "bug", lapses: 6 } })) });
    open();
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    fireEvent.click(screen.getByRole("button", { name: /^Again/ }));
    const title = await screen.findByRole("heading", { name: "This one keeps slipping." });
    await waitFor(() => expect(document.activeElement).toBe(title));
    expect(screen.getByText("We paused bug after 6 misses. Bring it back from the library when you are ready.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "See it in the library" }).getAttribute("href")).toMatch(/^\/learn\/phrases\/?\?mode=library$/);
    expect(screen.queryByText("ảnh chụp màn hình")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    const prompt = await screen.findByText("ảnh chụp màn hình");
    await waitFor(() => expect(document.activeElement).toBe(prompt));
  });

  it("refetches and says so when another tab rated the card first (X6)", async () => {
    let queue = queueFixture();
    serve(
      () => libraryFixture(),
      () => queue,
    );
    route("POST", { [RATINGS]: () => failure(409, { error: { code: "card_not_due" } }) });
    open();
    fireEvent.click(await screen.findByRole("button", { name: "Reveal" }));
    queue = queueFixture({ cards: [secondCard] });
    fireEvent.click(screen.getByRole("button", { name: /^Good/ }));
    expect(await screen.findByText("Updated on another device.")).toBeTruthy();
    expect(await screen.findByText("ảnh chụp màn hình")).toBeTruthy();
  });

  it("names another topic when nothing is due in the chosen one (L8)", async () => {
    serve(
      () => libraryFixture(),
      () => queueFixture({ topic: "Meetings", due: 0, cards: [], suggestion: "Bugs and testing" }),
    );
    open("mode=review&topic=Meetings");
    expect(await screen.findByText("Nothing due in Meetings. Try Bugs and testing.")).toBeTruthy();
    fireEvent.click(within(screen.getByRole("tabpanel")).getByRole("button", { name: "Bugs and testing" }));
    expect(replace).toHaveBeenLastCalledWith("/learn/phrases/?mode=review&topic=Bugs+and+testing", { scroll: false });
  });

  it("tells a learner with no cards where words come from", async () => {
    serve(
      () => libraryFixture({ started: 0, due: 0 }),
      () => queueFixture({ due: 0, due_total: 0, cards: [] }),
    );
    open("mode=review");
    expect(await screen.findByText("Words show up here after your first session.")).toBeTruthy();
  });

  it("lists words with topic, source, meaning, example and state, filtered by topic (AC-04.4, AC-04.2)", async () => {
    serve(() => libraryFixture({ words: [libraryWordFixture({ state: "learning", next_review_days: 3, strength: 3 }), pausedWord, newWord] }));
    open("mode=library");
    const [first, paused, fresh] = await wordCards();
    if (!first || !paused || !fresh) throw new Error("three word cards expected");
    const bug = within(first);
    expect(bug.getByText("Bugs and testing")).toBeTruthy();
    expect(bug.getByText("Starter")).toBeTruthy();
    expect(bug.getByRole("heading", { level: 2 }).textContent).toBe("bugnoun");
    expect(bug.getByText("lỗi phần mềm").getAttribute("lang")).toBe("vi");
    expect(bug.getByText("I found a bug in the login form.")).toBeTruthy();
    expect(bug.getByRole("img", { name: "Strength 3 of 5" })).toBeTruthy();
    expect(bug.getByText("Next review in 3 days")).toBeTruthy();
    expect(within(paused).getByText("Paused")).toBeTruthy();
    expect(within(fresh).getByText("Not started")).toBeTruthy();
    expect(apiMock.GET.mock.calls.some(([path]) => path === "/api/phrases/review")).toBe(false);
  });

  it("filters the library in the browser from the one response (AC-04.4)", async () => {
    serve(() => libraryFixture());
    open("mode=library&topic=Meetings");
    const cards = await wordCards();
    expect(cards.map((card) => within(card).getByRole("heading").textContent)).toEqual(["agendanoun"]);
  });

  it("shows the L8 empty state for an unknown topic in the address", async () => {
    serve(() => libraryFixture());
    open("mode=library&topic=Deployment");
    expect(await screen.findByText("No words in Deployment yet. Try Bugs and testing.")).toBeTruthy();
    expect(within(screen.getByRole("tabpanel")).queryAllByRole("listitem")).toHaveLength(0);
  });

  it("brings a paused card back, announces it and keeps focus on the word (L7)", async () => {
    const back = { ...pausedWord, state: "due" as const, next_review_days: 0 };
    let words = libraryFixture().words;
    serve(() => libraryFixture({ words }));
    route("POST", {
      [RESUME]: () => {
        words = words.map((word) => (word.item_id === back.item_id ? back : word));
        return reply(back);
      },
    });
    open("mode=library");
    fireEvent.click(await screen.findByRole("button", { name: "Bring it back" }));
    expect(await screen.findByText("screenshot is back. It is due today.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Bring it back" })).toBeNull();
    await waitFor(() => expect(document.activeElement?.id).toBe("word-A2-W-T1-05"));
    expect(apiMock.POST.mock.calls.find(([path]) => path === RESUME)?.[1]).toEqual({ params: { path: { card_id: pausedWord.card_id } } });
  });

  it("holds every Bring it back while one resume is pending", async () => {
    const otherPaused = libraryWordFixture({ item_id: "A2-W-T2-02", term: "stand-up", topic: "Meetings", state: "paused", card_id: "00000000-0000-4000-8000-0000000000c3" });
    serve(() => libraryFixture({ words: [pausedWord, otherPaused] }));
    route("POST", { [RESUME]: () => new Promise(() => undefined) });
    open("mode=library");
    const [first] = await screen.findAllByRole("button", { name: "Bring it back" });
    if (!first) throw new Error("a paused word expected");
    fireEvent.click(first);
    await waitFor(() => expect(screen.getAllByRole("button", { name: "Bring it back" }).map((button) => button.getAttribute("aria-disabled"))).toEqual(["true", "true"]));
    fireEvent.click(screen.getAllByRole("button", { name: "Bring it back" })[1] ?? first);
    expect(apiMock.POST.mock.calls.filter(([path]) => path === RESUME)).toHaveLength(1);
  });

  it("shows the empty pack line when no words are visible (BR-14)", async () => {
    serve(() => libraryFixture({ total: 0, started: 0, due: 0, paused: 0, topics: [], words: [] }));
    open();
    expect(await screen.findByText("No words yet.")).toBeTruthy();
    expect(screen.queryByRole("tablist")).toBeNull();
  });

  it("offers a retry when the library fails to load", async () => {
    let fail = true;
    serve(() => libraryFixture());
    route("GET", {
      "/api/me": () => reply(me),
      "/api/phrases/library": () => (fail ? failure(500) : reply(libraryFixture())),
      "/api/phrases/review": () => reply(queueFixture()),
    });
    open();
    const retry = await screen.findByRole("button", { name: "Try again" }, { timeout: 5000 });
    fail = false;
    fireEvent.click(retry);
    expect(await screen.findByRole("heading", { level: 1, name: "Phrases" })).toBeTruthy();
  });
});
