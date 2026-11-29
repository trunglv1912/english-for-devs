import { checkScreen, EVENING, expect, finishWarmUp, onboardedUser, playSet, rate, startSession, test, UNIT_ONE } from "./support";

test("AC-01.2 tonight's session runs the warm-up, the tense step and a practice set, and Session done names each (AC-01.3, AC-01.5, D25, D73)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "ac012");

  const session = page.getByRole("region", { name: "Tonight’s session" });
  await expect(session.getByRole("listitem")).toHaveCount(3);
  await expect(session.getByText(UNIT_ONE.title, { exact: true })).toBeVisible();
  await expect(session.getByText("Step 1 of 4 · Concept")).toBeVisible();
  await expect(session.getByText("Practice · 7 questions")).toBeVisible();
  await expect(session.getByText("A2 set", { exact: true })).toBeVisible();
  const pattern = page.getByRole("region", { name: "Tonight’s pattern" });
  await expect(pattern.getByText("Key rule", { exact: true })).toBeVisible();
  await expect(pattern.locator('[lang="vi"]').first()).toBeVisible();
  await checkScreen(page, "s01-today-three-steps");

  await startSession(page);
  const wide = test.info().project.name === "desktop";
  const bar = page.getByRole("region", { name: "Tonight's session" });
  if (wide) await expect(bar.getByText("Session · 1 of 3")).toBeVisible();
  for (let card = 1; card <= 10; card++) await rate(page, "Good");
  await finishWarmUp(page);

  await expect(page.getByRole("heading", { level: 1, name: UNIT_ONE.title })).toBeFocused();
  if (wide) {
    await expect(bar.getByText("Session · 2 of 3")).toBeVisible();
    await expect(bar.getByRole("button", { name: "Next: Practice set" })).toBeDisabled();
  } else {
    await expect(page.getByRole("progressbar", { name: "Tense path" })).toHaveAttribute("aria-valuetext", "0 / 1");
  }
  await checkScreen(page, "s01-session-tense");
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("heading", { name: "Step done" })).toBeFocused();
  await page.getByRole("button", { name: "Next: Practice set" }).filter({ visible: true }).click();

  await expect(page.getByRole("button", { name: "Check" })).toBeVisible();
  await expect(page.getByRole("progressbar", { name: "Set progress" }).first()).toHaveAttribute("aria-valuetext", "A2 set · 1 / 7");
  if (wide) {
    await expect(bar.getByText("Session · 3 of 3")).toBeVisible();
    await expect(bar.getByRole("button", { name: "Finish" })).toBeDisabled();
  }
  await checkScreen(page, "s01-session-practice");
  expect(await playSet(page, () => "right")).toBe(7);
  await expect(page.getByRole("heading", { name: "Set done" })).toBeFocused();
  await expect(page.getByText("7 of 7 right first time")).toBeVisible();
  await checkScreen(page, "s01-session-practice-done");

  await page.getByRole("button", { name: "Finish" }).filter({ visible: true }).click();
  await expect(page).toHaveURL(/\/session\/done\/$/);
  await expect(page.getByRole("heading", { level: 1, name: "10 of 10 correct" })).toBeFocused();
  await expect(page.getByText(`${UNIT_ONE.title} · step 1 of 4 done`)).toBeVisible();
  await expect(page.getByText("Practice: 7 of 7 right first time")).toBeVisible();
  await expect(page.getByRole("link", { name: /^Practise the/ })).toHaveCount(0);
  await checkScreen(page, "s01-session-done-three-steps");

  await page.getByRole("link", { name: "Back to Today" }).click();
  await expect(page.getByRole("heading", { name: "Done for tonight" })).toBeVisible();
  await expect(page.getByRole("button", { name: /^Start/ })).toHaveCount(0);
});
