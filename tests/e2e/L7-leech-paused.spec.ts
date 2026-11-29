import { checkScreen, EVENING, expect, onboardedUser, openPhrases, revealAndRate, seedCards, startSession, test, wordCards } from "./support";

const LEECH = "developer";

test("L7 the 6th lapse in Review pauses the card; the library shows it as Paused and Bring it back makes it due (BR-33, D78, D79)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "l7");
  seedCards(email, 1, 0, 5);

  await openPhrases(page);
  expect(await revealAndRate(page, () => "Again")).toBe(LEECH);
  await expect(page.getByRole("heading", { name: "This one keeps slipping." })).toBeFocused();
  await expect(page.getByText(`We paused ${LEECH} after 6 misses. Bring it back from the library when you are ready.`)).toBeVisible();
  await checkScreen(page, "s06-leech");

  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByText("All caught up.")).toBeFocused();
  await expect(page.getByRole("tab", { name: "Review 0" })).toBeVisible();

  await page.getByRole("link", { name: "Browse the library" }).click();
  await expect(page).toHaveURL(/\?mode=library$/);
  await page.getByRole("group", { name: "Topic" }).getByRole("button", { name: "Team and roles" }).click();
  const card = wordCards(page).filter({ has: page.getByRole("heading", { name: new RegExp(`^${LEECH}`) }) });
  await expect(card.getByText("Paused")).toBeVisible();
  await checkScreen(page, "s06-library-paused");

  await card.getByRole("button", { name: "Bring it back" }).click();
  await expect(page.getByRole("status").filter({ hasText: `${LEECH} is back. It is due today.` })).toBeVisible();
  await expect(card.getByRole("heading")).toBeFocused();
  await expect(card.getByText("Due today")).toBeVisible();
  await expect(card.getByRole("button", { name: "Bring it back" })).toHaveCount(0);

  await page.getByRole("tab", { name: "Review 1" }).click();
  await expect(page.getByText("1 left · Team and roles")).toBeVisible();
});

test("L7 the 6th lapse in tonight's warm-up shows the notice and the warm-up goes on without the card (BR-33)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "l7-warm");
  seedCards(email, 1, 0, 5);
  await page.reload();
  await startSession(page);

  const notice = page.getByRole("heading", { name: "This one keeps slipping." });
  for (let card = 0; card < 12 && !(await notice.count()); card++) await revealAndRate(page, (term) => (term === LEECH ? "Again" : "Good"));
  await expect(notice).toBeFocused();
  await checkScreen(page, "s06-leech-warm-up");
  await page.getByRole("button", { name: "See it in the library" }).click();
  const leave = page.getByRole("dialog", { name: "Leave this session?" });
  await expect(leave).toBeVisible();
  await expect(leave.getByRole("link", { name: "Leave" })).toHaveAttribute("href", /^\/learn\/phrases\/?\?mode=library$/);
  await leave.getByRole("button", { name: "Keep going" }).click();
  await expect(leave).toBeHidden();

  await page.getByRole("button", { name: "Continue" }).click();
  const rated: string[] = [];
  while (!(await page.getByRole("heading", { name: "Warm-up done" }).count())) rated.push(await revealAndRate(page, () => "Good"));
  expect(rated).not.toContain(LEECH);
});
