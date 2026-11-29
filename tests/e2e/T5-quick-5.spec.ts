import { checkScreen, EVENING, expect, onboardedUser, rate, test } from "./support";

test("T5 Quick 5 runs one warm-up step on the usual screens, counts as tonight's light session, and leaves no second session (BR-36, D88)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "t5");

  const quick = page.getByRole("region", { name: "Only 5 minutes?" });
  await expect(quick).toBeVisible();
  const body = (await quick.getByText(/^Review \d+ phrases?\. Counts as a light session\.$/).textContent()) ?? "";
  const cards = Number(/\d+/.exec(body)?.[0]);
  expect(cards).toBeGreaterThan(0);
  expect(cards).toBeLessThanOrEqual(10);
  await checkScreen(page, "s01-today-quick");

  await quick.getByRole("button", { name: "Quick 5" }).click();
  await expect(page).toHaveURL(/\/session\/$/);
  if (test.info().project.name === "desktop") {
    await expect(page.getByRole("region", { name: "Tonight's session" }).getByText("Session · 1 of 1")).toBeVisible();
  }
  for (let card = 1; card <= cards; card++) await rate(page, "Good");
  await expect(page.getByRole("heading", { name: "Warm-up done" })).toBeVisible();
  await expect(page.getByRole("button", { name: /^Next:/ })).toHaveCount(0);
  await checkScreen(page, "s01-session-quick-done");
  await page.getByRole("button", { name: "Finish" }).filter({ visible: true }).click();
  await expect(page).toHaveURL(/\/session\/done\/$/);
  await expect(page.getByRole("heading", { level: 1, name: `${cards} of ${cards} correct` })).toBeFocused();

  await page.getByRole("link", { name: "Back to Today" }).click();
  await expect(page.getByRole("heading", { name: "Done for tonight" })).toBeVisible();
  await expect(page.getByText(/1-day streak · \d of 7 this week · 0 freezes$/)).toBeVisible();
  await expect(page.getByRole("region", { name: "Only 5 minutes?" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: /^Start/ })).toHaveCount(0);
});
