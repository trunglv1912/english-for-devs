import { EVENING, expect, onboardedUser, rate, startSession, test } from "./support";

test("AC-01.5 the session shows its progress and keeps Next disabled until the step is done", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "ac015");
  await startSession(page);

  const wide = test.info().project.name === "desktop";
  await expect(page.getByRole("navigation", { name: "Main" })).toHaveCount(0);
  if (wide) {
    const bar = page.getByRole("region", { name: "Tonight's session" });
    await expect(bar.getByText("Session · 1 of 3")).toBeVisible();
    await expect(bar.getByRole("button", { name: "Exit" })).toBeVisible();
    await expect(bar.getByRole("button", { name: "Next: Tense path" })).toBeDisabled();
    await expect(page.getByRole("button", { name: "Leave session" })).toBeHidden();
  } else {
    await expect(page.getByRole("button", { name: "Leave session" })).toBeVisible();
    await expect(page.getByRole("progressbar", { name: "Warm-up" })).toHaveText("1 / 10");
    await expect(page.getByRole("region", { name: "Tonight's session" })).toBeHidden();
  }

  await rate(page, "Good");
  await expect(page.getByRole("progressbar", { name: "Warm-up" })).toHaveAttribute("aria-valuetext", "2 / 10");
  await expect(page.locator("main section p[tabindex='-1']")).toBeFocused();
});
