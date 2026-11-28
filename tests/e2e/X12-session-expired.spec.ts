import { checkScreen, expect, onboardedUser, test } from "./support";

test("X12 an expired session routes to Sign in with the email prefilled", async ({ page }) => {
  const email = await onboardedUser(page, "x12");
  await page.goto("/settings/");
  await expect(page.getByRole("heading", { name: "Settings", level: 1 })).toBeVisible();

  await expect(page.getByText("No teachers yet.", { exact: false })).toBeVisible();

  await page.context().clearCookies();
  await page.getByRole("link", { name: "Today" }).click();

  await expect(page).toHaveURL(/\/signin\/\?expired=1$/);
  await expect(page.getByRole("heading", { name: "Sign in to keep going" })).toBeVisible();
  await expect(page.getByLabel("Email")).toHaveValue(email);
  await checkScreen(page, "s12-session-expired");

  await page.getByRole("button", { name: "Send sign-in link" }).click();
  await expect(page.getByRole("heading", { name: "Check your inbox" })).toBeVisible();
});
