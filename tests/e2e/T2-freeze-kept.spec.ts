import { checkScreen, EVENING, expect, finishSession, onboardedUser, rate, seedHistory, startSession, test } from "./support";

test("T2 a freeze keeps the streak over a missed day, Today says so without blame, and the fifth full session earns one back (AC-01.8, BR-34, D89, D94)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "t2-kept");
  seedHistory(email, ["10", "9", "8", "7", "6", "5", "4", "3", "2"]);
  await page.reload();

  const welcome = page.getByRole("region", { name: "Welcome back" });
  await expect(welcome).toContainText("A freeze kept your 9-day streak.");
  await expect(welcome).not.toContainText(/missed|\d+ days? ago/);
  await expect(page.getByText(/9-day streak · \d of 7 this week · 0 freezes$/)).toBeVisible();
  await expect(page.getByText("1 freeze used", { exact: true })).toBeVisible();
  await expect(page.getByRole("img", { name: /^Practised on \d+ of the last 14 days, 1 freeze used$/ })).toBeVisible();
  await expect(page.getByRole("button", { name: /^Start · about \d+ min$/ })).toBeVisible();
  await checkScreen(page, "s01-today-freeze-kept");

  await startSession(page);
  for (let card = 1; card <= 10; card++) await rate(page, "Good");
  await finishSession(page);
  await expect(page.getByText("You earned a streak freeze.")).toBeVisible();
  await checkScreen(page, "s01-session-done-freeze");

  await page.getByRole("link", { name: "Back to Today" }).click();
  await expect(page.getByRole("heading", { name: "Done for tonight" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Welcome back" })).toHaveCount(0);
  await expect(page.getByText(/10-day streak · \d of 7 this week · 1 freeze$/)).toBeVisible();
});
