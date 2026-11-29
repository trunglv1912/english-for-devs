import { checkScreen, EVENING, expect, onboardedUser, seedCards, seedProgress, test } from "./support";

test("T4 with every word scheduled for later and every tense unit done, tonight is a practice set only (BR-32, D95)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "t4-empty");
  seedCards(email, 1000, 30);
  seedProgress(email, 1000);
  await page.reload();

  const session = page.getByRole("region", { name: "Tonight’s session" });
  await expect(session.getByRole("listitem")).toHaveCount(1);
  await expect(session.getByText(/^Practice · \d+ questions$/)).toBeVisible();
  await expect(session.getByText(/^(A1|A2|B1|B2|C1) set$/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Nothing due tonight" })).toHaveCount(0);
  await expect(page.getByRole("region", { name: "Tonight’s pattern" })).toHaveCount(0);
  await checkScreen(page, "s01-today-practice-only");
});
