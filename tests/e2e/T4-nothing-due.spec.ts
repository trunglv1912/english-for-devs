import { checkScreen, EVENING, expect, onboardedUser, seedCards, test } from "./support";

test("T4 with every word scheduled for later, Today says nothing is due", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "t4-empty");
  seedCards(email, 1000, 30);
  await page.reload();

  await expect(page.getByRole("heading", { name: "Nothing due tonight" })).toBeVisible();
  await expect(page.getByText("You’re all caught up.")).toBeVisible();
  await expect(page.getByRole("button", { name: /^Start/ })).toHaveCount(0);
  await checkScreen(page, "s01-today-empty");
});
