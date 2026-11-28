import { checkScreen, expect, latestMail, test, uniqueEmail } from "./support";

test("A7 an email that is not invited sees the same Check your inbox and gets the waitlist email (AC-10.9)", async ({ page }) => {
  const email = uniqueEmail("a7");
  await page.goto("/signin/");
  await expect(page.getByRole("heading", { name: "Sound natural at work." })).toBeVisible();
  await checkScreen(page, "s12-sign-in");

  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("heading", { name: "Check your inbox" })).toBeVisible();
  await expect(page.getByText(email)).toBeVisible();
  await expect(page.getByRole("button", { name: /resend in \d+ s/ })).toBeDisabled();

  const mail = await latestMail(email);
  expect(mail.Text).toContain("is by invitation for now.");
  expect(mail.Text).not.toContain("/auth/confirm/");
});
