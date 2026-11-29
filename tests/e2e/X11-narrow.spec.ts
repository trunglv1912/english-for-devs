import { EVENING, expect, finishSession, onboardedUser, openTenses, rate, startSession, test, UNIT_ONE, type Locator, type Page } from "./support";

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
