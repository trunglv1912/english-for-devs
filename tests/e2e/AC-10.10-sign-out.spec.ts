import { expect, newPage, onboardedUser, signIn, test } from "./support";

test("AC-10.10 Sign out ends this device's session and lands on Sign in", async ({ page }) => {
  const email = await onboardedUser(page, "ac1010a");
  await page.goto("/settings/");
  await expect(page.getByText(email)).toBeVisible();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page).toHaveURL(/\/signin\/$/);
  await expect(page.getByRole("heading", { name: "Sound natural at work." })).toBeVisible();

  await page.goBack();
  await expect(page).toHaveURL(/\/signin\//);
  await expect(page.getByText(email)).toHaveCount(0);

  await page.goto("/today/");
  await expect(page).toHaveURL(/\/signin\/$/);
});

test("AC-10.10 Sign out everywhere ends the sessions on other devices (A11)", async ({ page, browser }) => {
  const email = await onboardedUser(page, "ac1010b");
  const other = await newPage(browser);
  await signIn(other, email, /\/today\/$/);

  await page.goto("/settings/");
  await page.getByRole("button", { name: "Sign out everywhere" }).click();
  await expect(page).toHaveURL(/\/signin\/$/);

  await other.bringToFront();
  await other.evaluate(() => document.dispatchEvent(new Event("visibilitychange", { bubbles: true })));
  await expect(other).toHaveURL(/\/signin\//);
  await other.context().close();
});
