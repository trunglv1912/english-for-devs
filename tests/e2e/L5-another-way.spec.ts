import { answer, checkScreen, EVENING, expect, nextQuestion, onboardedUser, seedProgress, test } from "./support";

test("L5 after three failed runs the unit shows the rule another way, and the next unit stays locked", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "l5");
  seedProgress(email, 0, 3);
  await page.goto("/learn/tenses/");

  await expect(page.getByText("Unit 1 · A2 · step 3 of 4")).toBeVisible();
  const another = page.getByRole("region", { name: "Let’s look at it another way" });
  await expect(another.getByText("Key rule", { exact: true })).toBeVisible();
  await expect(another.getByRole("listitem")).toHaveCount(2);
  await expect(page.getByText("Unit 2 opens when you score 80% or more in practice.")).toBeVisible();
  await checkScreen(page, "s05-l5");

  await expect(another.getByRole("heading", { level: 2, name: "Let’s look at it another way" })).toBeVisible();
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator("form p[tabindex='-1']")).toBeFocused();
  await answer(page, "ship", "Not quite");
  await nextQuestion(page);
  await answer(page, "writed", "Not quite");
  await nextQuestion(page);
  await answer(page, "Yesterday I deploy the new version.", "Compare with this answer");
  await page.getByRole("button", { name: "Not yet" }).click();
  await page.getByRole("button", { name: "Finish" }).click();
  await expect(page.getByRole("heading", { name: "0 of 3 right" })).toBeFocused();
  await expect(page.getByRole("region", { name: "Let’s look at it another way" })).toBeVisible();
  await page.goto("/learn/tenses/?unit=A2-T-02");
  await expect(page.getByText("Unit 1 · A2 · step 3 of 4")).toBeVisible();
});
