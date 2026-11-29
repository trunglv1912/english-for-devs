import { answerItem, checkScreen, EVENING, expect, nextInSet, onboardedUser, test } from "./support";

test("AC-11.4 a missed question shows why, comes back once after the last new question, and the set ends as done (BR-30, D71)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "ac114");
  await page.goto("/learn/practice/?set=A1");
  const progress = page.getByRole("progressbar", { name: "Set progress" });
  await expect(progress).toHaveAttribute("aria-valuetext", "A1 set · 1 / 10");

  const missed = await answerItem(page, "wrong");
  await expect(page.getByRole("status").filter({ hasText: "Not quite" })).toBeVisible();
  await checkScreen(page, "s15-feedback-wrong");
  for (let question = 2; question <= 10; question++) {
    await nextInSet(page);
    await answerItem(page, "right");
  }
  await nextInSet(page);

  await expect(page.getByText("You missed this one earlier. Try it again.")).toBeVisible();
  await expect(progress).toHaveAttribute("aria-valuetext", "Again 1 / 1");
  await expect(progress).toHaveAttribute("aria-valuenow", "10");
  await checkScreen(page, "s15-returned");
  expect((await answerItem(page, "right")).id).toBe(missed.id);
  await expect(nextInSet(page)).resolves.toBe(false);

  await expect(page.getByRole("heading", { name: "Set done" })).toBeFocused();
  await expect(page.getByText("9 of 10 right first time")).toBeVisible();
  await expect(page.getByText("1 came back")).toBeVisible();
  await expect(page.getByRole("link", { name: "Practise the 1 miss now" })).toBeVisible();
});
