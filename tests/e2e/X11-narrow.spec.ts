import { EVENING, expect, finishWarmUp, onboardedUser, rate, startSession, test, type Locator, type Page } from "./support";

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
  await finishWarmUp(page);
  await expect(page.getByRole("heading", { level: 1, name: "10 of 10 correct" })).toBeVisible();
  await fitsWidth(page);
});

test("X11 with large text the docked action covers neither the tab bar nor the answer", async ({ page }) => {
  test.skip(test.info().project.name === "desktop", "a phone-width check");
  await page.clock.setFixedTime(EVENING);
  await page.setViewportSize({ width: 320, height: 568 });
  await page.addInitScript(() => document.addEventListener("DOMContentLoaded", () => (document.documentElement.style.fontSize = "200%")));
  await onboardedUser(page, "x11-text");

  const start = page.locator('[data-dock="tabs"]');
  const tabs = page.getByRole("navigation", { name: "Main" }).getByRole("list");
  await expect(start).toBeVisible();
  expect((await box(start)).y + (await box(start)).height).toBeLessThanOrEqual((await box(tabs)).y + 1);
  await fitsWidth(page);

  await startSession(page);
  await page.getByRole("button", { name: "Reveal" }).click();
  const answer = page.getByRole("status", { name: "Answer" });
  await expect(answer).toBeVisible();
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  const dock = page.locator('[data-dock="page"]');
  expect((await box(answer)).y + (await box(answer)).height).toBeLessThanOrEqual((await box(dock)).y + 1);
  await fitsWidth(page);
});
