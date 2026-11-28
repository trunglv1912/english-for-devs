import { checkScreen, expect, test } from "./support";

test("A5 a typo in a common domain is caught before sending", async ({ page }) => {
  await page.goto("/signin/");
  await page.getByLabel("Email").fill("minh.tran@gmial.com");
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByText("Did you mean gmail.com?")).toBeVisible();
  await expect(page.getByRole("button", { name: "Use minh.tran@gmail.com" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Keep it" })).toBeVisible();
  await checkScreen(page, "s12-sign-in-typo");

  await page.getByLabel("Email").fill("minh.tran@example");
  await expect(page.getByText("Did you mean gmail.com?")).toBeHidden();
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByText("Enter an email like minh.tran@example.com.")).toBeVisible();
});
