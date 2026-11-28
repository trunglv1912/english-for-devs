import { readFile } from "node:fs/promises";
import { checkScreen, expect, onboardedUser, test } from "./support";

test.describe("S14 settings", () => {
  test("language, appearance and your work save and persist (AC-10.3, AC-10.6, AC-10.7)", async ({ page }) => {
    await onboardedUser(page, "s14a");
    await page.goto("/settings/");
    await expect(page.getByRole("heading", { name: "Settings", level: 1 })).toBeVisible();
    await expect(page.getByText(/Share progress report/)).toHaveCount(0);
    await checkScreen(page, "s14-settings");

    const language = page.locator("section", { has: page.getByRole("heading", { name: "Language and appearance" }) });
    await page.getByLabel("Explain mistakes in").selectOption("en");
    await expect(language.getByRole("status")).toHaveText("Saved");

    await page.getByRole("radio", { name: "Dark" }).check();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await expect(language.getByRole("status")).toHaveText("Saved");
    await checkScreen(page, "s14-settings-dark");

    await page.getByLabel("Role").selectOption("tech_lead");
    await expect(page.getByText("Updated. Your history stays.")).toBeVisible();
    await page.getByLabel("New phrases per day").selectOption("20");

    await page.evaluate(() => localStorage.clear());
    await page.reload();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await expect(page.getByRole("radio", { name: "Dark" })).toBeChecked();
    await expect(page.getByLabel("Explain mistakes in")).toHaveValue("en");
    await expect(page.getByLabel("Role")).toHaveValue("tech_lead");
    await expect(page.getByLabel("New phrases per day")).toHaveValue("20");

    await page.getByRole("radio", { name: "System" }).check();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "system");
  });

  test("teachers can be added, edited and removed (AC-10.5, S7)", async ({ page }) => {
    await onboardedUser(page, "s14t");
    await page.goto("/settings/");
    const teachers = page.locator("section", { has: page.getByRole("heading", { name: "Teachers" }) });
    await expect(teachers.getByText("No teachers yet.", { exact: false })).toBeVisible();

    await teachers.getByRole("button", { name: "Add teacher" }).click();
    await teachers.getByLabel("Name").fill("Lan Pham");
    await teachers.getByLabel("Email").fill("lan.pham@example.com");
    await checkScreen(page, "s14-settings-teacher-form");
    await teachers.getByRole("button", { name: "Save" }).click();
    await expect(teachers.getByRole("status")).toHaveText("Lan Pham added.");
    await expect(teachers.getByText("lan.pham@example.com")).toBeVisible();

    await teachers.getByRole("button", { name: "Edit Lan Pham" }).click();
    await teachers.getByLabel("Email").fill("lan.pham+new@example.com");
    await teachers.getByRole("button", { name: "Save" }).click();
    await expect(teachers.getByRole("status")).toHaveText("Lan Pham updated.");
    await expect(teachers.getByText("lan.pham+new@example.com")).toBeVisible();

    await teachers.getByRole("button", { name: "Edit Lan Pham" }).click();
    await teachers.getByRole("button", { name: "Remove teacher" }).click();
    await expect(teachers.getByRole("status")).toHaveText("Lan Pham can no longer see your work.");
    await expect(teachers.getByText("lan.pham+new@example.com")).toHaveCount(0);

    const longName = "Nguyễn".repeat(13);
    await teachers.getByRole("button", { name: "Add teacher" }).click();
    await expect(teachers.getByLabel("Name")).toBeFocused();
    await teachers.getByLabel("Name").fill(longName);
    await teachers.getByLabel("Email").fill("lan.pham@example.com");
    await teachers.getByRole("button", { name: "Save" }).click();
    await expect(teachers.getByRole("status")).toHaveText(`${longName} added.`);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  });

  test("data download is one JSON file and keep original is off (AC-10.4)", async ({ page }) => {
    const email = await onboardedUser(page, "s14d");
    await page.goto("/settings/");
    await expect(page.getByText("Your account, settings and teachers as a JSON file")).toBeVisible();
    const download = page.waitForEvent("download");
    await page.getByRole("button", { name: "Download" }).click();
    const file = await download;
    expect(file.suggestedFilename()).toMatch(/^my-data-\d{4}-\d{2}-\d{2}\.json$/);
    const exported = JSON.parse(await readFile(await file.path(), "utf8")) as { user: { email: string } };
    expect(exported.user.email).toBe(email);

    const keep = page.getByRole("switch", { name: "Keep original text of messages" });
    await expect(keep).not.toBeChecked();
    await keep.check();
    await expect(keep).toBeChecked();
    await page.reload();
    await expect(page.getByRole("switch", { name: "Keep original text of messages" })).toBeChecked();
  });
});
