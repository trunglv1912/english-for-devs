import { checkScreen, EVENING, expect, onboardedUser, rate, startSession, test } from "./support";

test("T1 a learner leaves mid-session, continues where they left, then starts over (AC-01.8)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "t1");
  await startSession(page);
  await page.goBack();
  await expect(page).toHaveURL(/\/today\/$/);
  await page.getByRole("link", { name: "Continue" }).click();
  await expect(page).toHaveURL(/\/session\/$/);
  await rate(page, "Good");
  await rate(page, "Easy");
  await expect(page.getByRole("button", { name: "Reveal" })).toBeVisible();

  const wide = test.info().project.name === "desktop";
  await page.getByRole("button", { name: wide ? "Exit" : "Leave session" }).click();
  const dialog = page.getByRole("dialog", { name: "Leave this session?" });
  await expect(dialog.getByText("Your progress is saved. You can continue until 04:00.")).toBeVisible();
  await checkScreen(page, "s01-leave-dialog");
  await dialog.getByRole("button", { name: "Keep going" }).click();
  await expect(dialog).toBeHidden();
  await page.getByRole("button", { name: wide ? "Exit" : "Leave session" }).click();
  await dialog.getByRole("link", { name: "Leave" }).click();

  await expect(page).toHaveURL(/\/today\/$/);
  await expect(page.getByRole("heading", { name: "Continue tonight’s session" })).toBeVisible();
  await expect(page.getByText(/^Step 1 of 1 · Warm-up · \d+ min left$/)).toBeVisible();
  await expect(page.getByText("Saved until 04:00.")).toBeVisible();
  await expect(page.getByText("Warm-up · 10 phrases")).toBeHidden();
  await expect(page.getByRole("button", { name: /^Start · about/ })).toHaveCount(0);
  await checkScreen(page, "s01-today-resume");

  await page.getByRole("link", { name: "Continue" }).click();
  await expect(page).toHaveURL(/\/session\/$/);
  await expect(page.getByRole("progressbar", { name: "Warm-up" })).toHaveAttribute("aria-valuetext", "3 / 10");

  await page.goto("/today/");
  await page.getByRole("button", { name: "Start over" }).click();
  await expect(page).toHaveURL(/\/session\/$/);
  await expect(page.getByRole("progressbar", { name: "Warm-up" })).toHaveAttribute("aria-valuetext", /^1 \/ \d+$/);
});
