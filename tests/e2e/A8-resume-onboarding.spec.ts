import { checkScreen, expect, newPage, newUser, signIn, test } from "./support";

test("A8 quitting at step 2 resumes at step 2 on the next sign-in", async ({ page, browser }) => {
  const email = await newUser(page, "a8");
  await page.getByText("Tech lead", { exact: true }).click();
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("heading", { name: "What matters most?" })).toBeVisible();
  await page.context().close();

  const later = await newPage(browser);
  await signIn(later, email, /\/onboarding\/$/);
  await expect(later.getByRole("heading", { name: "Pick up where you left off" })).toBeVisible();
  await expect(later.getByText("Step 2 of 3 · What matters most?")).toBeVisible();
  await checkScreen(later, "s13-onboarding-resume");

  await later.getByRole("button", { name: "Continue" }).click();
  await expect(later.getByRole("heading", { name: "What matters most?" })).toBeFocused();
  await later.getByRole("button", { name: "Back" }).click();
  await expect(later.getByRole("radio", { name: /Tech lead/ })).toBeChecked();
  await later.context().close();
});
