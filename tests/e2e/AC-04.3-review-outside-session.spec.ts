import { checkScreen, EVENING, expect, newPage, onboardedUser, openPhrases, revealAndRate, seedCards, signIn, test, warmUpCount } from "./support";

test("AC-04.3 a due card rated in Phrases › Review uses the same ratings and leaves tonight's count (AC-04.3, AC-04.5, D81)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "ac043");
  seedCards(email, 3, 0);
  await page.reload();
  const before = await warmUpCount(page);

  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Learn" }).click();
  await page.getByRole("navigation", { name: "Learn" }).getByRole("link", { name: "Phrases" }).click();
  await expect(page).toHaveURL(/\/learn\/phrases\/$/);
  await expect(page.getByRole("tab", { name: "Review 3", selected: true })).toBeVisible();
  await expect(page.getByText("96 words · 3 started")).toBeVisible();
  await expect(page.getByText("3 left · Team and roles")).toBeVisible();
  await expect(page.getByText("Say it in English")).toBeVisible();
  await checkScreen(page, "s06-phrases-review");

  await page.getByRole("button", { name: "Reveal" }).click();
  const group = page.getByRole("group", { name: "How well did you know it? Next review:" });
  await expect(group.getByRole("button")).toHaveText(["Again · 1 day", /^Hard · \d+ days?$/, /^Good · \d+ days?$/, /^Easy · \d+ days?$/]);
  await expect(page.getByText(/^Starter · seen 1 time$/)).toBeVisible();
  await checkScreen(page, "s06-phrases-revealed");
  await group.getByRole("button", { name: /^Good · / }).click();
  await expect(page.getByText("2 left · Team and roles")).toBeVisible();
  await expect(page.locator("p[lang='vi'][tabindex='-1']")).toBeFocused();
  await expect(page.getByRole("tab", { name: "Review 2", selected: true })).toBeVisible();

  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Today" }).click();
  await expect(page.getByText(`Warm-up · ${before - 1} phrases`)).toBeVisible();
});

test("X6 a card rated in another tab is no longer due: the second tab says so and moves on", async ({ page, browser }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "x6-phrases");
  seedCards(email, 2, 0);
  const other = await newPage(browser);
  await other.clock.setFixedTime(EVENING);
  await signIn(other, email, /\/today\/$/);

  await openPhrases(page);
  await openPhrases(other);
  await expect(other.getByText("2 left · Team and roles")).toBeVisible();
  await other.getByRole("button", { name: "Reveal" }).click();
  const term = await revealAndRate(page, () => "Good");
  await expect(page.getByText("1 left · Team and roles")).toBeVisible();

  await other.getByRole("button", { name: /^Good · / }).click();
  await expect(other.getByText("Updated on another device.")).toBeVisible();
  await expect(other.getByText("1 left · Team and roles")).toBeVisible();
  const next = await revealAndRate(other, () => "Good");
  expect(next).not.toBe(term);
  await expect(other.getByText("All caught up.")).toBeFocused();
  await checkScreen(other, "s06-phrases-done");
  await other.context().close();
});
