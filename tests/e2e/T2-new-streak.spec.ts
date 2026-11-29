import { checkScreen, EVENING, expect, onboardedUser, seedHistory, test } from "./support";

test("T2 after missed days with no freeze left, Today offers a new streak with no count of missed days (AC-01.8, BR-34, D89)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "t2-new");
  seedHistory(email, ["6", "5", "4"]);
  await page.reload();

  const welcome = page.getByRole("region", { name: "Welcome back" });
  await expect(welcome).toContainText("Start a new streak tonight.");
  await expect(welcome).not.toContainText(/missed|\d+ days?/);
  await expect(page.getByText(/(^|· )\d of 7 this week · 0 freezes$/)).toBeVisible();
  await expect(page.getByText(/-day streak/)).toHaveCount(0);
  await expect(page.getByText("Freeze used", { exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: /^Start · about \d+ min$/ })).toBeVisible();
  await checkScreen(page, "s01-today-new-streak");
});
