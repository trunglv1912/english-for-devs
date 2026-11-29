import { checkScreen, EVENING, expect, onboardedUser, openPhrases, seedCards, test, wordCards } from "./support";

test("L8 a topic with nothing to show names another topic in Review and in the library (D82)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "l8");
  seedCards(email, 3, 0);

  await openPhrases(page, "?mode=review&topic=Daily+work");
  await expect(page.getByText("Nothing due in Daily work. Try Team and roles.")).toBeVisible();
  await checkScreen(page, "s06-empty-topic-due");
  await page.getByRole("tabpanel").getByRole("button", { name: "Team and roles" }).click();
  await expect(page).toHaveURL(/\?mode=review&topic=Team\+and\+roles$/);
  await expect(page.getByText("3 left · Team and roles")).toBeVisible();

  await openPhrases(page, "?mode=library&topic=Deploys");
  await expect(page.getByText("No words in Deploys yet. Try Team and roles.")).toBeVisible();
  await expect(wordCards(page)).toHaveCount(0);
  await checkScreen(page, "s06-empty-topic");
  await page.getByRole("tabpanel").getByRole("button", { name: "Team and roles" }).click();
  await expect(wordCards(page)).toHaveCount(8);
});

test("L8 a learner with no cards yet opens on the library, and Review says where words come from", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "l8-new");

  await openPhrases(page);
  await expect(page.getByRole("tab", { name: "Library", selected: true })).toBeVisible();
  await expect(page.getByText("96 words · 0 started")).toBeVisible();
  await page.getByRole("tab", { name: "Review 0" }).click();
  await expect(page.getByText("Words show up here after your first session.")).toBeVisible();
  await checkScreen(page, "s06-review-no-cards");
});
