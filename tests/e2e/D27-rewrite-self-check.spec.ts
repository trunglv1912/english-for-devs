import { answer, checkScreen, EVENING, expect, nextQuestion, onboardedUser, openTenses, test, UNIT_ONE } from "./support";

test("D27 a rewrite that matches no listed answer is compared with the sample and marked by the learner", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "d27");
  await openTenses(page);
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByRole("button", { name: "Practise this · 3 questions" }).click();
  await answer(page, UNIT_ONE.choose, "Right");
  await nextQuestion(page);
  await answer(page, UNIT_ONE.fill, "Right");
  await nextQuestion(page);

  const mine = "Yesterday we deployed the new version.";
  await answer(page, mine, "Compare with this answer");
  const compare = page.getByRole("status").filter({ hasText: "Compare with this answer" });
  await expect(compare.getByText(UNIT_ONE.rewrite)).toBeVisible();
  await expect(compare.getByText(`You wrote: ${mine}`)).toBeVisible();
  await expect(page.getByRole("button", { name: "Not yet" })).toBeVisible();
  await checkScreen(page, "s05-practice-compare");

  await page.reload();
  await expect(page.getByRole("status").filter({ hasText: "Compare with this answer" })).toBeVisible();
  await page.getByRole("button", { name: "Mine matches" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Right" })).toBeFocused();
  await page.getByRole("button", { name: "Finish" }).click();
  await expect(page.getByRole("heading", { name: "3 of 3 right" })).toBeFocused();
});
