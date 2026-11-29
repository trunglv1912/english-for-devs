import { checkScreen, EVENING, expect, finishSession, onboardedUser, rate, test } from "./support";

test("T4 a new learner gets 10 new phrases, rates them all, and an Again card returns once (AC-01.3, AC-04.3, BR-23)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "t4");

  await expect(page.getByRole("heading", { name: "Tonight’s session" })).toBeVisible();
  await expect(page.getByText("Warm-up · 10 phrases")).toBeVisible();
  await expect(page.getByText("Past Simple: regular and irregular", { exact: true })).toBeVisible();
  await expect(page.getByText("Step 1 of 4 · Concept")).toBeVisible();
  await expect(page.getByText("0 of 7 this week")).toBeVisible();
  await checkScreen(page, "s01-today-ready");

  await page.getByRole("button", { name: /^Start · about \d+ min$/ }).click();
  await expect(page).toHaveURL(/\/session\/$/);
  await expect(page.getByText("What does it mean?")).toBeVisible();
  await checkScreen(page, "s06-review-prompt");

  await page.getByRole("button", { name: "Reveal" }).click();
  const answer = page.getByRole("status", { name: "Answer" });
  await expect(answer).toBeFocused();
  const first = (await answer.locator("span span").first().textContent()) ?? "";
  await expect(page.getByText(/^Starter · seen 0 times$/)).toBeVisible();
  const group = page.getByRole("group", { name: "How well did you know it? Next review:" });
  await expect(group.getByRole("button")).toHaveText(["Again · today", "Hard · 1 day", "Good · 2 days", "Easy · 8 days"]);
  await checkScreen(page, "s06-review-revealed");
  await page.getByRole("button", { name: "Again · today" }).click();

  const seen = [];
  for (let card = 2; card <= 10; card++) seen.push((await rate(page, "Good")).term);
  expect(seen).not.toContain(first);
  await expect(page.getByText("Say it in English")).toBeVisible();
  expect((await rate(page, "Good")).term).toBe(first);

  await expect(page.getByRole("heading", { name: "Warm-up done" })).toBeFocused();
  await checkScreen(page, "s06-warm-up-done");
  await finishSession(page);
  await expect(page.getByRole("heading", { level: 1, name: "9 of 10 correct" })).toBeVisible();
});
