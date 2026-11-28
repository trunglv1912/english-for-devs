import { expect, onboardedUser, test } from "./support";

test.use({ timezoneId: "Europe/Berlin" });

test("S14 the device time zone is saved without asking", async ({ page }) => {
  await onboardedUser(page, "tz");
  await expect
    .poll(async () => ((await (await page.request.get("/api/me")).json()) as { settings: { timezone: string } }).settings.timezone)
    .toBe("Europe/Berlin");
  await page.goto("/settings/");
  await expect(page.getByText("Europe/Berlin")).toHaveCount(0);
});
