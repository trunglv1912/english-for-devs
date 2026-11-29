import { checkScreen, EVENING, expect, onboardedUser, seedCards, startSession, test } from "./support";

test("T3 with 60 cards due, tonight takes 40 and spreads the rest (AC-04.5)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "t3");
  seedCards(email, 60, -1);
  await page.reload();

  await expect(page.getByText("Warm-up · 40 phrases")).toBeVisible();
  await expect(page.getByText("40 tonight. The rest are spread over 1 day")).toBeVisible();
  await checkScreen(page, "s01-today-catch-up");

  await startSession(page);
  await expect(page.getByRole("progressbar", { name: "Warm-up" })).toHaveAttribute("aria-valuetext", "1 / 40");
  await expect(page.getByText("Say it in English")).toBeVisible();
  await expect(page.getByLabel("Type it first (optional)")).toBeVisible();
});

test("T4 with every word scheduled for later, Today says nothing is due", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "t4-empty");
  seedCards(email, 1000, 30);
  await page.reload();

  await expect(page.getByRole("heading", { name: "Nothing due tonight" })).toBeVisible();
  await expect(page.getByText("New phrases arrive tomorrow.")).toBeVisible();
  await expect(page.getByRole("button", { name: /^Start/ })).toHaveCount(0);
  await checkScreen(page, "s01-today-empty");
});
