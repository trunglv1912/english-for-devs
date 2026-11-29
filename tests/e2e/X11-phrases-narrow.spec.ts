import { EVENING, expect, onboardedUser, openPhrases, seedCards, test, type Locator, type Page } from "./support";

async function fitsWidth(page: Page): Promise<void> {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
}

async function box(locator: Locator) {
  const found = await locator.boundingBox();
  if (!found) throw new Error("not visible");
  return found;
}

async function largeText(page: Page): Promise<void> {
  await page.addInitScript((css) => {
    document.addEventListener("DOMContentLoaded", () => document.head.append(Object.assign(document.createElement("style"), { textContent: css })));
  }, "body * { font-size: 28px !important; }");
}

async function dockAboveTabs(page: Page, height: number): Promise<void> {
  const dock = page.locator('[data-dock="tabs"]');
  const tabs = page.getByRole("navigation", { name: "Main" }).getByRole("list");
  await expect(dock).toBeVisible();
  expect((await box(dock)).y + (await box(dock)).height).toBeLessThanOrEqual((await box(tabs)).y + 1);
  expect((await box(tabs)).y + (await box(tabs)).height).toBeLessThanOrEqual(height + 1);
  const extra = await page.evaluate(() => (document.scrollingElement?.scrollHeight ?? 0) - window.innerHeight);
  expect(extra).toBeLessThanOrEqual(0);
}

const SCREENS = [
  { width: 390, height: 844, large: false },
  { width: 390, height: 664, large: false },
  { width: 320, height: 568, large: false },
  { width: 320, height: 568, large: true },
];

for (const screen of SCREENS) {
  const name = `${screen.width}×${screen.height}${screen.large ? " with large text" : ""}`;
  test(`X11 Phrases on a ${name} screen: no sideways scroll, ratings docked above the tab bar, chips scroll in one row`, async ({ page }) => {
    test.skip(test.info().project.name === "desktop", "a phone-size check");
    await page.clock.setFixedTime(EVENING);
    await page.setViewportSize({ width: screen.width, height: screen.height });
    if (screen.large) await largeText(page);
    const email = await onboardedUser(page, `x11-phrases-${screen.width}-${screen.height}${screen.large ? "l" : ""}`);
    seedCards(email, 2, 0);

    await openPhrases(page);
    await fitsWidth(page);
    await dockAboveTabs(page, screen.height);
    await page.getByRole("button", { name: "Reveal" }).click();
    const rates = page.getByRole("group", { name: "How well did you know it? Next review:" }).getByRole("button");
    await expect(rates).toHaveCount(4);
    for (const rate of await rates.all()) expect((await box(rate)).height).toBeGreaterThanOrEqual(44);
    if (!screen.large) {
      const answer = await box(page.getByRole("status", { name: "Answer" }));
      expect(answer.y + answer.height).toBeLessThanOrEqual((await box(page.locator('[data-dock="tabs"]'))).y + 1);
    }
    await fitsWidth(page);
    await dockAboveTabs(page, screen.height);

    const chips = page.getByRole("group", { name: "Topic" });
    const all = await box(chips.getByRole("button", { name: "All topics" }));
    const last = await box(chips.getByRole("button").last());
    expect(last.y).toBe(all.y);
    expect(all.height).toBeGreaterThanOrEqual(44);

    await page.getByRole("tab", { name: "Library" }).click();
    await expect(page.getByRole("tabpanel").getByRole("listitem").first()).toBeVisible();
    await fitsWidth(page);
    const switcher = page.getByRole("tablist", { name: "Mode" });
    await page.getByRole("tabpanel").getByRole("listitem").nth(20).scrollIntoViewIfNeeded();
    expect((await box(switcher)).y).toBeGreaterThanOrEqual(0);
    const pinned = await box(chips);
    expect(pinned.y + pinned.height).toBeLessThanOrEqual(screen.height / 2);
  });
}
