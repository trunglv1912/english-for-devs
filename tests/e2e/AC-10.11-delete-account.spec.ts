import { checkScreen, expect, linkFrom, onboardedUser, signIn, test } from "./support";

test("AC-10.11 deleting is confirmed by email, starts the grace period, and can be cancelled (AC-10.13, S5)", async ({ page }) => {
  const email = await onboardedUser(page, "ac1011");
  await page.goto("/settings/");
  await page.getByRole("button", { name: "Delete account" }).click();
  const dialog = page.getByRole("dialog", { name: "Delete your account?" });
  await expect(dialog).toBeVisible();
  await checkScreen(page, "s14-delete-dialog");
  await dialog.getByRole("button", { name: "Email me the link" }).click();
  await expect(page.getByText("Check your inbox to confirm the deletion.")).toBeVisible();

  const link = await linkFrom(email, "/account/delete/");
  await page.goto(link);
  await expect(page.getByRole("heading", { name: "Delete your account?" })).toBeVisible();
  await expect(page.getByText(`Account: ${email}`)).toBeVisible();
  await checkScreen(page, "s14-delete-confirm");
  await page.reload();
  await expect(page.getByRole("button", { name: "Delete account" })).toBeEnabled();
  await page.getByRole("button", { name: "Delete account" }).click();
  await expect(page.getByRole("heading", { name: /^Deletion scheduled for / })).toBeVisible();
  await checkScreen(page, "s14-delete-scheduled");

  await page.goto(link);
  await expect(page.getByRole("heading", { name: "This link has expired" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Go to Settings" })).toBeVisible();

  await page.goto("/today/");
  await expect(page).toHaveURL(/\/signin\//);
  await signIn(page, email, /\/settings\/$/);
  const banner = page.getByRole("region", { name: /^Deletion scheduled for / });
  await expect(banner).toBeVisible();
  await checkScreen(page, "s14-settings-deletion-pending");
  await banner.getByRole("button", { name: "Keep my account" }).click();
  await expect(page.getByText("Deletion cancelled. Your account stays.")).toBeVisible();
  await expect(banner).toHaveCount(0);
});

test("AC-10.11 a dead delete link sends the user to Settings", async ({ page }) => {
  await page.goto("/account/delete/?t=not-a-token");
  await expect(page.getByRole("heading", { name: "This link has expired" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Go to Settings" })).toHaveAttribute("href", "/settings/");
});
