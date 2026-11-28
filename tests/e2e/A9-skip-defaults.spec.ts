import { expect, newUser, test } from "./support";

test("A9 skipping every step stores the defaults, visible in Settings", async ({ page }) => {
  await newUser(page, "a9");
  for (let step = 1; step <= 3; step++) {
    await expect(page.getByText(`Step ${step} of 3`)).toBeVisible();
    await page.getByRole("button", { name: "Skip" }).click();
  }
  await expect(page.getByText("10 minutes, built for a software engineer talking to clients.")).toBeVisible();
  await page.getByRole("button", { name: "Start" }).click();
  await expect(page).toHaveURL(/\/today\/$/);

  await page.goto("/settings/");
  await expect(page.getByLabel("Explain mistakes in")).toHaveValue("vi");
  await expect(page.getByLabel("Role")).toHaveValue("software_engineer");
  await expect(page.getByLabel("What matters most")).toHaveValue("clients");
  await expect(page.getByLabel("Default length")).toHaveValue("10");
  await expect(page.getByLabel("Reminder")).toHaveValue("21:00");
  await expect(page.getByRole("switch", { name: "Keep original text of messages" })).not.toBeChecked();
});
