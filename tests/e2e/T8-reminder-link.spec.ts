import { checkScreen, expect, newPage, onboardedUser, remindTonight, test, type Page } from "./support";

async function fitsWidth(page: Page): Promise<void> {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
}

async function savedReminder(page: Page): Promise<string> {
  await page.goto("/settings/");
  return page.getByLabel("Reminder").inputValue();
}

test("T8 the reminder email opens a page that changes the time or stops reminders with one button and no sign-in (AC-01.7, BR-37, AC-10.12, D90)", async ({ page, browser }) => {
  const email = await onboardedUser(page, "t8");
  const links = await remindTonight(email);
  const chosen = await savedReminder(page);
  expect(chosen).toMatch(/^\d\d:\d\d$/);

  const guest = await newPage(browser);
  await guest.setViewportSize(page.viewportSize() ?? { width: 1280, height: 800 });
  await guest.goto(links.change);
  await expect(guest.getByRole("heading", { level: 1, name: "Your reminder" })).toBeVisible();
  await expect(guest.getByText(`You get a reminder at ${chosen} when you have not started a session.`)).toBeVisible();
  await expect(guest.getByRole("radio", { name: chosen })).toBeChecked();
  await expect(guest.getByText(email)).toHaveCount(0);
  await expect(guest.getByRole("navigation", { name: "Main" })).toHaveCount(0);
  await checkScreen(guest, "reminder-page");
  expect(await savedReminder(page)).toBe(chosen);

  const other = (await guest.getByRole("radio").evaluateAll((radios) => radios.map((radio) => radio.getAttribute("value")))).find((value) => value !== chosen) ?? "";
  await guest.getByRole("radio", { name: other }).check();
  await guest.getByRole("button", { name: "Save" }).click();
  await expect(guest.getByRole("status").filter({ hasText: `Saved. Your reminder is at ${other}.` })).toBeVisible();
  expect(await savedReminder(page)).toBe(other);

  await guest.goto(links.stop);
  const stop = guest.getByRole("button", { name: "Stop reminders" });
  await expect(stop).toBeFocused();
  await stop.press("Enter");
  await expect(guest.getByRole("status").filter({ hasText: "Reminders are off. You can turn them back on in Settings." })).toBeVisible();
  await expect(guest.getByRole("button", { name: "Stop reminders" })).toHaveCount(0);
  await expect(guest.getByRole("button", { name: "Save" })).toBeFocused();
  await checkScreen(guest, "reminder-stopped");
  expect(await savedReminder(page)).toBe("none");
  expect(await guest.context().cookies()).toEqual([]);

  await guest.goto("/reminder/?t=v1.not-a-real-link");
  await expect(guest.getByText("This link no longer works. Sign in to change your reminder in Settings.")).toBeVisible();
  await expect(guest.getByRole("link", { name: "Sign in" })).toBeVisible();
  await checkScreen(guest, "reminder-invalid");

  if (test.info().project.name !== "desktop") {
    await guest.setViewportSize({ width: 320, height: 568 });
    await guest.goto(links.change);
    const save = guest.getByRole("button", { name: "Save" });
    await expect(save).toHaveAttribute("aria-disabled", "true");
    await expect(guest.getByRole("radio", { checked: true })).toHaveCount(0);
    await expect(guest.getByRole("button", { name: "Stop reminders" })).toHaveCount(0);
    await fitsWidth(guest);
    await guest.getByRole("radio", { name: chosen }).check();
    await save.focus();
    await save.press("Enter");
    const saved = guest.getByRole("status").filter({ hasText: `Saved. Your reminder is at ${chosen}.` });
    await expect(saved).toBeInViewport();
    await expect(save).toBeFocused();
  }
  await guest.context().close();
});
