import { EVENING, expect, onboardedUser, test } from "./support";

test("AC-01.1 the 10 / 20 control on Today saves the session length", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "ac011");
  const length = page.getByRole("radiogroup", { name: "Session length" });
  await expect(length.getByRole("radio", { name: "10 min" })).toBeChecked();

  const saved = page.waitForResponse((response) => response.url().endsWith("/api/me/settings") && response.request().method() === "PATCH");
  await length.getByRole("radio", { name: "20 min" }).check();
  expect((await saved).ok()).toBe(true);
  await expect(length.getByRole("radio", { name: "20 min" })).toBeChecked();

  await page.reload();
  await expect(page.getByRole("radiogroup", { name: "Session length" }).getByRole("radio", { name: "20 min" })).toBeChecked();
  await page.getByRole("link", { name: "Settings" }).click();
  await expect(page.getByLabel("Default length")).toHaveValue("20");
});
