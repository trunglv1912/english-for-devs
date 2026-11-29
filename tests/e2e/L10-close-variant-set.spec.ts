import { answerItem, EVENING, expect, nextInSet, onboardedUser, shownItem, test } from "./support";

test("L10 a close variant in a practice set is Also correct and counts as right first time", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "l10");
  await page.goto("/learn/practice/?set=A1");
  let variants = 0;
  for (;;) {
    const item = await shownItem(page);
    const variant = item.accept.find((text) => text.toLowerCase() !== item.answer.toLowerCase());
    await answerItem(page, variant ? "also" : "right");
    if (variant && item.accept[0] === variant) {
      await expect(page.getByRole("status").filter({ hasText: "Also correct" })).toBeVisible();
      variants += 1;
    }
    if (!(await nextInSet(page))) break;
  }
  expect(variants).toBeGreaterThanOrEqual(3);
  await expect(page.getByRole("heading", { name: "Set done" })).toBeFocused();
  await expect(page.getByText("10 of 10 right first time")).toBeVisible();
  await expect(page.getByText(/came back/)).toHaveCount(0);
});
