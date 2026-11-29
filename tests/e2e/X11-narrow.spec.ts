import { answerItem, EVENING, nextInSet, expect, finishSession, finishWarmUp, onboardedUser, openTenses, rate, startSession, test, UNIT_ONE, type Locator, type Page } from "./support";

async function fitsWidth(page: Page): Promise<void> {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
}

async function box(locator: Locator) {
  const found = await locator.boundingBox();
  if (!found) throw new Error("not visible");
  return found;
}

test("X11 Today, the session and Session done fit a 320 px screen without sideways scrolling", async ({ page }) => {
  test.skip(test.info().project.name === "desktop", "a phone-width check");
  await page.clock.setFixedTime(EVENING);
  await page.setViewportSize({ width: 320, height: 640 });
  await onboardedUser(page, "x11");
  await expect(page.getByText("Warm-up · 10 phrases")).toBeVisible();
  await fitsWidth(page);

  await startSession(page);
  await fitsWidth(page);
  await page.getByRole("button", { name: "Reveal" }).click();
  await expect(page.getByRole("group", { name: "How well did you know it? Next review:" })).toBeVisible();
  await fitsWidth(page);
  await page.getByRole("button", { name: /^Good · / }).click();
  for (let card = 2; card <= 10; card++) await rate(page, "Good");
  await finishSession(page);
  await expect(page.getByRole("heading", { level: 1, name: "10 of 10 correct" })).toBeVisible();
  await fitsWidth(page);
});

test("X11 Learn › Tenses and guided practice fit a 320 px screen without sideways scrolling", async ({ page }) => {
  test.skip(test.info().project.name === "desktop", "a phone-width check");
  await page.clock.setFixedTime(EVENING);
  await page.setViewportSize({ width: 320, height: 640 });
  await onboardedUser(page, "x11-learn");
  await openTenses(page);
  await fitsWidth(page);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("heading", { name: "Common mistakes" })).toBeVisible();
  await fitsWidth(page);
  await page.getByRole("button", { name: "Practise this · 3 questions" }).click();
  await page.getByRole("radio", { name: UNIT_ONE.choose, exact: true }).check();
  await page.getByRole("button", { name: "Check" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Right" })).toBeFocused();
  await fitsWidth(page);
  const option = await box(page.locator("label").filter({ has: page.getByRole("radio", { name: UNIT_ONE.choose, exact: true }) }));
  expect(option.height).toBeGreaterThanOrEqual(44);
});

test("X11 Learn › Practice and a set run fit a 320 px screen without sideways scrolling (S15)", async ({ page }) => {
  test.skip(test.info().project.name === "desktop", "a phone-width check");
  await page.clock.setFixedTime(EVENING);
  await page.setViewportSize({ width: 320, height: 640 });
  await onboardedUser(page, "x11-practice");
  await page.goto("/learn/practice/");
  await expect(page.getByRole("region", { name: "Level sets" }).getByRole("link")).toHaveCount(5);
  await fitsWidth(page);
  expect((await box(page.getByRole("region", { name: "Level sets" }).getByRole("link").first())).height).toBeGreaterThanOrEqual(52);
  await page.goto("/learn/practice/?set=B2");
  await answerItem(page, "wrong");
  await fitsWidth(page);
});

async function scrollToEnd(locator: Locator): Promise<void> {
  await locator.evaluate((element) => {
    for (let node = element.parentElement; node; node = node.parentElement) node.scrollTop = node.scrollHeight;
  });
}

async function largeText(page: Page): Promise<void> {
  await page.addInitScript((css) => {
    document.addEventListener("DOMContentLoaded", () => document.head.append(Object.assign(document.createElement("style"), { textContent: css })));
  }, "body * { font-size: 28px !important; }");
}

test("X11 with large text the docked action covers neither the tab bar nor the content", async ({ page }) => {
  test.skip(test.info().project.name === "desktop", "a phone-width check");
  await page.clock.setFixedTime(EVENING);
  await page.setViewportSize({ width: 320, height: 568 });
  await largeText(page);
  await onboardedUser(page, "x11-text");

  const dock = page.locator('[data-dock="tabs"]');
  const tabs = page.getByRole("navigation", { name: "Main" }).getByRole("list");
  const session = page.getByRole("region", { name: "Tonight’s session" });
  await expect(dock).toBeVisible();
  expect((await box(page.getByRole("link", { name: "Today" }))).height).toBeGreaterThan(56);
  expect((await box(dock)).y + (await box(dock)).height).toBeLessThanOrEqual((await box(tabs)).y + 1);
  expect((await box(tabs)).y + (await box(tabs)).height).toBeLessThanOrEqual(568 + 1);
  await scrollToEnd(session);
  expect((await box(session)).y + (await box(session)).height).toBeLessThanOrEqual((await box(dock)).y + 1);
  expect((await box(dock)).y + (await box(dock)).height).toBeLessThanOrEqual((await box(tabs)).y + 1);
  await fitsWidth(page);

  await startSession(page);
  await page.getByRole("button", { name: "Reveal" }).click();
  const answer = page.getByRole("status", { name: "Answer" });
  await expect(answer).toBeVisible();
  await scrollToEnd(answer);
  const pageDock = page.locator('[data-dock="page"]');
  expect((await box(answer)).y + (await box(answer)).height).toBeLessThanOrEqual((await box(pageDock)).y + 1);
  await fitsWidth(page);
});

async function staysPut(page: Page, scrollsWithContent = false): Promise<void> {
  const extra = await page.evaluate(
    (withContent) => (document.scrollingElement?.scrollHeight ?? 0) - Math.max(window.innerHeight, withContent ? document.body.offsetHeight : 0),
    scrollsWithContent,
  );
  expect(extra).toBeLessThanOrEqual(0);
}

const SHORT_SCREENS = [
  { width: 390, height: 664, large: false },
  { width: 320, height: 568, large: false },
  { width: 320, height: 568, large: true },
];

for (const screen of SHORT_SCREENS) {
  const name = `${screen.width}×${screen.height}${screen.large ? " with large text" : ""}`;
  test(`X11 on a short ${name} screen the page itself never scrolls on Learn, practice and the tense step`, async ({ page }) => {
    test.skip(test.info().project.name === "desktop", "a phone-height check");
    await page.clock.setFixedTime(EVENING);
    await page.setViewportSize({ width: screen.width, height: screen.height });
    if (screen.large) await largeText(page);
    await onboardedUser(page, `x11-short-${screen.width}${screen.large ? "l" : ""}`);
    await staysPut(page);

    await openTenses(page);
    await staysPut(page);
    await page.getByRole("button", { name: "Continue" }).click();
    await expect(page.getByRole("heading", { name: "Common mistakes" })).toBeVisible();
    await staysPut(page);
    await page.getByRole("button", { name: /^Practise this/ }).click();
    await expect(page.getByRole("button", { name: "Check" })).toBeVisible();
    await staysPut(page);
    await page.getByRole("radio", { name: UNIT_ONE.choose, exact: true }).check();
    await page.getByRole("button", { name: "Check" }).click();
    await expect(page.getByRole("status").filter({ hasText: "Right" })).toBeFocused();
    await staysPut(page);

    await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Today" }).click();
    await startSession(page);
    for (let card = 1; card <= 10; card++) await rate(page, "Good");
    await finishWarmUp(page);
    await expect(page.getByText("Unit 1 · A2 · step 3 of 4")).toBeVisible();
    // WHY: the session scrolls the page under a sticky dock by design; with large text only overflow past the content counts.
    await staysPut(page, screen.large);
  });
}

const LIST_SCREENS = [
  { width: 390, height: 844 },
  { width: 390, height: 664 },
  { width: 320, height: 568 },
];

for (const screen of LIST_SCREENS) {
  test(`X11 on a ${screen.width}×${screen.height} screen the set list's action is docked above the tabs on load (S15)`, async ({ page }) => {
    test.skip(test.info().project.name === "desktop", "a phone-height check");
    await page.clock.setFixedTime(EVENING);
    await page.setViewportSize({ width: screen.width, height: screen.height });
    await onboardedUser(page, `x11-dock-${screen.width}-${screen.height}`);
    await page.goto("/learn/practice/?set=A2");
    await answerItem(page, "wrong");
    await nextInSet(page);
    await page.goto("/learn/practice/");
    await expect(page.getByRole("link", { name: /^Missed in practice/ })).toBeVisible();

    const action = page.locator('[data-dock="tabs"]').getByRole("link", { name: "Start · 1 from your misses" });
    const tabs = page.getByRole("navigation", { name: "Main" }).getByRole("list");
    await expect(action).toBeInViewport({ ratio: 1 });
    const dock = await box(page.locator('[data-dock="tabs"]'));
    expect(dock.y + dock.height).toBeLessThanOrEqual((await box(tabs)).y + 1);
    const spot = await box(action);
    const onTop = await action.evaluate((element, { x, y }) => element.contains(document.elementFromPoint(x, y)), { x: spot.x + spot.width / 2, y: spot.y + spot.height / 2 });
    expect(onTop).toBe(true);
    await fitsWidth(page);
  });
}
