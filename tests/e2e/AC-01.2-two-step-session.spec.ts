import { checkScreen, EVENING, expect, finishWarmUp, onboardedUser, rate, startSession, test, UNIT_ONE } from "./support";

test("AC-01.2 tonight's session runs the warm-up, then the tense step, and Session done names the tense step (AC-01.5, D25)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "ac012");

  const session = page.getByRole("region", { name: "Tonight’s session" });
  await expect(session.getByRole("listitem")).toHaveCount(2);
  await expect(session.getByText(UNIT_ONE.title, { exact: true })).toBeVisible();
  await expect(session.getByText("Step 1 of 4 · Concept")).toBeVisible();
  const pattern = page.getByRole("region", { name: "Tonight’s pattern" });
  await expect(pattern.getByText("Key rule", { exact: true })).toBeVisible();
  await expect(pattern.getByText("Pattern", { exact: true })).toBeVisible();
  await expect(pattern.locator('[lang="vi"]').first()).toBeVisible();
  await checkScreen(page, "s01-today-two-steps");

  await startSession(page);
  const wide = test.info().project.name === "desktop";
  if (wide) {
    const bar = page.getByRole("region", { name: "Tonight's session" });
    await expect(bar.getByText("Session · 1 of 2")).toBeVisible();
    await expect(bar.getByRole("button", { name: "Next: Tense path" })).toBeDisabled();
  }
  for (let card = 1; card <= 10; card++) await rate(page, "Good");
  await finishWarmUp(page);

  await expect(page).toHaveURL(/\/session\/$/);
  await expect(page.getByRole("heading", { level: 1, name: UNIT_ONE.title })).toBeFocused();
  await expect(page.getByText("Unit 1 · A2 · step 1 of 4")).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Main" })).toHaveCount(0);
  if (wide) {
    const bar = page.getByRole("region", { name: "Tonight's session" });
    await expect(bar.getByText("Session · 2 of 2")).toBeVisible();
    await expect(bar.getByRole("button", { name: "Finish" })).toBeDisabled();
  } else {
    await expect(page.getByRole("progressbar", { name: "Tense path" })).toHaveAttribute("aria-valuetext", "0 / 1");
  }
  await checkScreen(page, "s01-session-tense");

  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("heading", { name: "Step done" })).toBeFocused();
  await page.getByRole("button", { name: "Finish" }).filter({ visible: true }).click();
  await expect(page).toHaveURL(/\/session\/done\/$/);
  await expect(page.getByRole("heading", { level: 1, name: "10 of 10 correct" })).toBeFocused();
  await expect(page.getByText(`${UNIT_ONE.title} · step 1 of 4 done`)).toBeVisible();
  await checkScreen(page, "s01-session-done-tense");

  await page.getByRole("link", { name: "Back to Today" }).click();
  await expect(page.getByRole("heading", { name: "Done for tonight" })).toBeVisible();
  await expect(page.getByRole("button", { name: /^Start/ })).toHaveCount(0);
});
