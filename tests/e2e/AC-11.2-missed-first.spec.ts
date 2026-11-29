import { checkScreen, EVENING, expect, onboardedUser, playSet, test, type Page } from "./support";

async function openPractice(page: Page): Promise<void> {
  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Learn" }).click();
  await page.getByRole("navigation", { name: "Learn" }).getByRole("link", { name: "Practice" }).click();
  await expect(page).toHaveURL(/\/learn\/practice\/$/);
  await expect(page.getByRole("heading", { level: 1, name: "Practice" })).toBeVisible();
}

test("AC-11.2 the questions missed in a set come first as Missed in practice, and a right first try clears them (AC-11.1, BR-31, AC-11.5)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "ac112");
  await openPractice(page);

  await expect(page.getByText("No misses to practise. A question you get wrong shows up here.")).toBeVisible();
  const rows = page.getByRole("region", { name: "Level sets" }).getByRole("link");
  await expect(rows).toHaveCount(5);
  await expect(rows.first()).toContainText("A1 set");
  await expect(rows.first()).toContainText("Tenses · Patterns");
  await expect(rows.first()).toContainText("10 Qs");
  await expect(rows.last()).toContainText("C1 set");
  await expect(rows.last()).toContainText("7 Qs");
  await expect(page.getByRole("link", { name: "Start · A1 set" })).toBeVisible();
  await checkScreen(page, "s15-sets-new");

  await rows.filter({ hasText: "A2 set" }).click();
  await expect(page).toHaveURL(/\?set=A2$/);
  await expect(page.getByRole("progressbar", { name: "Set progress" })).toHaveAttribute("aria-valuetext", "A2 set · 1 / 10");
  await checkScreen(page, "s15-run");
  expect(await playSet(page, (index, returned) => (index < 3 && !returned ? "wrong" : "right"))).toBe(13);
  await expect(page.getByRole("heading", { name: "Set done" })).toBeFocused();
  await expect(page.getByText("7 of 10 right first time")).toBeVisible();
  await expect(page.getByText("3 came back")).toBeVisible();
  await checkScreen(page, "s15-result");

  await expect(page).toHaveURL(/\/learn\/practice\/$/);
  await page.reload();
  await expect(page.getByRole("heading", { name: "Set done" })).toHaveCount(0);
  const missed = page.getByRole("link", { name: /^Missed in practice/ });
  await expect(missed).toContainText("3 due");
  await expect(missed).toContainText("Questions you missed in the last 60 days. About 2 min.");
  await expect(rows.filter({ hasText: "A2 set" })).toContainText("10 Qs");
  await expect(page.getByRole("link", { name: "Start · 3 from your misses" })).toBeVisible();
  await checkScreen(page, "s15-sets");

  await page.getByRole("link", { name: "Start · 3 from your misses" }).click();
  await expect(page).toHaveURL(/\?set=missed$/);
  await expect(page.getByRole("progressbar", { name: "Set progress" })).toHaveAttribute("aria-valuetext", "Missed in practice · 1 / 3");
  expect(await playSet(page, () => "right")).toBe(3);
  await expect(page.getByText("3 of 3 right first time")).toBeVisible();
  await expect(page.getByRole("link", { name: /^Practise the/ })).toHaveCount(0);

  await page.getByRole("button", { name: "Back to sets" }).click();
  await expect(page.getByText("No misses to practise. A question you get wrong shows up here.")).toBeVisible();
});
