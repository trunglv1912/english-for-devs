import { checkScreen, EVENING, expect, onboardedUser, openPhrases, seedCards, test, wordCards } from "./support";

test("AC-04.4 the library lists every pack word with its state and the topic chips filter both modes (AC-04.4, AC-04.2, D77, D84)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "ac044");
  seedCards(email, 10, 0);

  await openPhrases(page, "?mode=library");
  await expect(page.getByText("96 words · 10 started")).toBeVisible();
  const chips = page.getByRole("group", { name: "Topic" }).getByRole("button");
  await expect(chips).toHaveCount(13);
  await expect(chips.first()).toHaveText("All topics");
  await expect(chips.first()).toHaveAttribute("aria-pressed", "true");
  await expect(wordCards(page)).toHaveCount(96);
  const first = wordCards(page).first();
  await expect(first.getByText("Team and roles")).toBeVisible();
  await expect(first.getByText("Starter")).toBeVisible();
  await expect(first.getByText("Due today")).toBeVisible();
  await expect(first.locator("[lang='vi']")).toBeVisible();

  await page.getByRole("group", { name: "Topic" }).getByRole("button", { name: "Daily work" }).click();
  await expect(page).toHaveURL(/\?mode=library&topic=Daily\+work$/);
  await expect(page.getByRole("button", { name: "Daily work", pressed: true })).toBeVisible();
  await expect(wordCards(page)).toHaveCount(8);
  await expect(wordCards(page).filter({ hasText: "Due today" })).toHaveCount(2);
  await expect(wordCards(page).filter({ hasText: "Not started" })).toHaveCount(6);
  await checkScreen(page, "s06-library-topic");

  await page.getByRole("tab", { name: "Review 2" }).click();
  await expect(page).toHaveURL(/\?mode=review&topic=Daily\+work$/);
  await expect(page.getByText("2 left · Daily work")).toBeVisible();
  await checkScreen(page, "s06-review-topic");
});
