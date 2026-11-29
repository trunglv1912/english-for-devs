import { checkScreen, EVENING, expect, finishSession, onboardedUser, rate, startSession, test } from "./support";

test("AC-01.4 Session done shows the score, topics and misses, then Today says done for tonight", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "ac014");
  await startSession(page);

  const missed = [await rate(page, "Again"), await rate(page, "Again")];
  for (let card = 3; card <= 10; card++) await rate(page, "Good");
  for (const miss of missed) expect(await rate(page, "Hard")).toEqual(miss);
  await finishSession(page);

  await expect(page.getByRole("heading", { level: 1, name: "8 of 10 correct" })).toBeFocused();
  await expect(page.getByText(/^Session done · \d+ min$/)).toBeVisible();
  await expect(page.getByText("Strong set. One more look at the items below will fix the rest.")).toBeVisible();
  await expect(page.getByText("1 day", { exact: true })).toBeVisible();
  await expect(page.getByText("1 of 7", { exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "By topic" })).toBeVisible();
  await expect(page.getByRole("img", { name: /^Strength [1-5] of 5$/ }).first()).toBeVisible();
  const misses = page.getByRole("region", { name: "Look at these again" });
  for (const miss of missed) await expect(misses.getByText(miss.term, { exact: true })).toBeVisible();
  await expect(misses.locator('[lang="vi"]')).toHaveCount(2);
  await expect(page.getByText(/^Tomorrow: \d+ phrases? due\. Your progress is saved\.$/)).toBeVisible();
  await checkScreen(page, "s01-session-done");

  await page.getByRole("link", { name: "Back to Today" }).click();
  await expect(page).toHaveURL(/\/today\/$/);
  await expect(page.getByRole("heading", { name: "Done for tonight" })).toBeVisible();
  await expect(page.getByText("10 phrases reviewed.")).toBeVisible();
  await expect(page.getByText("1-day streak · 1 of 7 this week")).toBeVisible();
  await checkScreen(page, "s01-today-done");
  await page.getByRole("link", { name: "See summary" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "8 of 10 correct" })).toBeVisible();
});
