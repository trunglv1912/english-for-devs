import { checkScreen, EVENING, expect, onboardedUser, seedCards, seedHistory, test } from "./support";

test("T2 after missed days with no freeze left, Today offers a new streak with no count of missed days, and a backlog starts as a catch-up (AC-01.8, AC-04.5, BR-34, D89)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "t2-new");
  seedHistory(email, ["6", "5", "4"]);
  await page.reload();

  const welcome = page.getByRole("region", { name: "Welcome back" });
  await expect(welcome).toContainText("Start a new streak tonight.");
  await expect(welcome).not.toContainText(/missed|\d+ days?/);
  await expect(page.getByText(/(^|· )\d of 7 this week · 0 freezes$/)).toBeVisible();
  await expect(page.getByText(/-day streak/)).toHaveCount(0);
  await expect(page.getByText(/^\d+ freezes? used$/)).toHaveCount(0);
  await expect(page.getByRole("button", { name: /^Start · about \d+ min$/ })).toBeVisible();
  await checkScreen(page, "s01-today-new-streak");

  seedCards(email, 60, -1);
  await page.reload();
  await expect(welcome).toContainText("Tonight is a short catch-up.");
  await expect(page.getByText("40 tonight. The rest are spread over 1 day")).toBeVisible();
  await page.getByRole("button", { name: "Start catch-up" }).click();
  await expect(page).toHaveURL(/\/session\/$/);
  await expect(page.getByRole("progressbar", { name: "Warm-up" })).toHaveAttribute("aria-valuetext", "1 / 40");
});
