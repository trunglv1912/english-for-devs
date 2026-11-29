import { checkScreen, EVENING, expect, onboardedUser, seedCards, seedProgress, test } from "./support";

test("T4 with every word scheduled for later and every tense unit done, Today says nothing is due", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "t4-empty");
  seedCards(email, 1000, 30);
  seedProgress(email, 1000);
  await page.reload();

  await expect(page.getByRole("heading", { name: "Nothing due tonight" })).toBeVisible();
  await expect(page.getByText("You’re all caught up.")).toBeVisible();
  await expect(page.getByRole("button", { name: /^Start/ })).toHaveCount(0);
  await checkScreen(page, "s01-today-empty");
});
