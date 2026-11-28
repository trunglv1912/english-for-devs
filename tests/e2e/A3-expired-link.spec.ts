import { checkScreen, expect, fixtureEmail, freshAccount, linkFrom, signIn, test } from "./support";

test("A3 a used link offers to send a new one to the same email", async ({ page }) => {
  const email = fixtureEmail(test.info(), "a3");
  await freshAccount(email);
  await signIn(page, email, /\/onboarding\/$/);
  const used = await linkFrom(email, "/auth/confirm/");
  await page.context().clearCookies();

  await page.goto(used);
  await expect(page.getByRole("heading", { name: "This link has expired" })).toBeVisible();
  await expect(page.getByText(`To ${email}`)).toBeVisible();
  await checkScreen(page, "s12-link-expired");

  await page.getByRole("button", { name: "Send a new link" }).click();
  await expect(page.getByRole("heading", { name: "Check your inbox" })).toBeVisible();
  expect(await linkFrom(email, "/auth/confirm/", 2)).not.toBe(used);
});

test("A3 a link without a token goes back to Sign in", async ({ page }) => {
  await page.goto("/auth/confirm/");
  await expect(page.getByRole("heading", { name: "This link has expired" })).toBeVisible();
  await page.getByRole("link", { name: "Back to sign in" }).click();
  await expect(page).toHaveURL(/\/signin\/$/);
});
