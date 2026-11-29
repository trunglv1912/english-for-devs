import { checkScreen, expect, linkFrom, linkCount, onboardedUser, rate, startSession, test } from "./support";

test("X12 an expired session routes to Sign in with the email prefilled, then back to the same screen", async ({ page }) => {
  const email = await onboardedUser(page, "x12");
  await page.goto("/settings/");
  await expect(page.getByRole("heading", { name: "Settings", level: 1 })).toBeVisible();
  await expect(page.getByText("No teachers yet.", { exact: false })).toBeVisible();

  await page.context().clearCookies();
  await page.reload();

  await expect(page).toHaveURL(/\/signin\/\?expired=1$/);
  await expect(page.getByRole("heading", { name: "Sign in to keep going" })).toBeVisible();
  await expect(page.getByLabel("Email")).toHaveValue(email);
  await checkScreen(page, "s12-session-expired");

  const before = await linkCount(email, "/auth/confirm/");
  await page.getByRole("button", { name: "Send sign-in link" }).click();
  await expect(page.getByRole("heading", { name: "Check your inbox" })).toBeFocused();
  await page.goto(await linkFrom(email, "/auth/confirm/", before + 1));
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page).toHaveURL(/\/settings\/$/);
});

test("X12 a visitor who never signed in sees the normal Sign in", async ({ page }) => {
  await page.goto("/settings/");
  await expect(page).toHaveURL(/\/signin\/$/);
  await expect(page.getByRole("heading", { name: "Sound natural at work." })).toBeVisible();
});

test("X12 an expired session in the middle of a warm-up returns to the session after sign-in", async ({ page }) => {
  const email = await onboardedUser(page, "x12s");
  await startSession(page);
  await rate(page, "Good");
  await expect(page.getByRole("progressbar", { name: "Warm-up" })).toHaveAttribute("aria-valuetext", "2 / 10");

  await page.context().clearCookies();
  await page.reload();
  await expect(page).toHaveURL(/\/signin\/\?expired=1$/);

  const before = await linkCount(email, "/auth/confirm/");
  await page.getByRole("button", { name: "Send sign-in link" }).click();
  await page.goto(await linkFrom(email, "/auth/confirm/", before + 1));
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page).toHaveURL(/\/session\/$/);
  await expect(page.getByRole("progressbar", { name: "Warm-up" })).toHaveAttribute("aria-valuetext", "2 / 10");
});
