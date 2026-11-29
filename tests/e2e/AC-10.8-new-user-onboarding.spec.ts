import { checkScreen, expect, newUser, test } from "./support";

test("AC-10.8 a new email goes through onboarding to Today, and answers reach Settings (AC-10.2, AC-10.6)", async ({ page }) => {
  await page.clock.setFixedTime(new Date("2026-11-28T20:30:00+07:00"));
  await newUser(page, "ac108");

  await expect(page.getByText("Step 1 of 3")).toBeVisible();
  const language = page.getByLabel("Explain mistakes in");
  await expect(language.locator("option")).toHaveText(["Tiếng Việt", "English only"]);
  await expect(language.locator('option[lang="vi"]')).toHaveCount(1);
  await checkScreen(page, "s13-onboarding-step-1");
  await language.selectOption("en");
  await page.getByText("QA engineer", { exact: true }).click();
  await page.getByRole("button", { name: "Continue" }).click();

  await expect(page.getByRole("heading", { name: "What matters most?" })).toBeFocused();
  await checkScreen(page, "s13-onboarding-step-2");
  await page.getByText("Speak up in meetings", { exact: true }).click();
  await page.getByRole("button", { name: "Continue" }).click();

  await expect(page.getByRole("heading", { name: "Your evening session" })).toBeFocused();
  await checkScreen(page, "s13-onboarding-step-3");
  await page.getByText("20 minutes", { exact: true }).click();
  await page.getByLabel("Remind me at").selectOption("none");
  await page.getByRole("button", { name: "Continue" }).click();

  await expect(page.getByRole("heading", { name: "Your first session is ready" })).toBeVisible();
  await expect(page.getByText("20 minutes, built for a QA engineer speaking up in meetings.")).toBeVisible();
  await checkScreen(page, "s13-onboarding-ready");
  await page.getByRole("button", { name: "Start" }).click();

  await expect(page).toHaveURL(/\/today\/$/);
  await expect(page.getByRole("heading", { name: "Tonight’s session" })).toBeVisible();
  await expect(page.getByRole("radiogroup", { name: "Session length" }).getByRole("radio", { name: "20 min" })).toBeChecked();

  await page.goto("/");
  await expect(page).toHaveURL(/\/today\/$/);
  await page.getByRole("link", { name: "Settings" }).click();
  await expect(page.getByLabel("Explain mistakes in")).toHaveValue("en");
  await expect(page.getByLabel("Role")).toHaveValue("qa_engineer");
  await expect(page.getByLabel("What matters most")).toHaveValue("meetings");
  await expect(page.getByLabel("Default length")).toHaveValue("20");
  await expect(page.getByLabel("Reminder")).toHaveValue("none");
});
