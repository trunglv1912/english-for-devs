import { answerItem, checkScreen, EVENING, expect, newPage, nextInSet, onboardedUser, signIn, test } from "./support";

test("AC-11.5 a set left halfway resumes at its question, and a second device sees the move (X6)", async ({ page, browser }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "ac115");
  await page.goto("/learn/practice/?set=B1");
  const progress = page.getByRole("progressbar", { name: "Set progress" });
  await expect(progress).toHaveAttribute("aria-valuetext", "B1 set · 1 / 10");
  await answerItem(page, "right");
  await nextInSet(page);
  await answerItem(page, "right");
  await nextInSet(page);

  await page.getByRole("navigation", { name: "Learn" }).getByRole("link", { name: "Practice" }).click();
  const row = page.getByRole("region", { name: "Level sets" }).getByRole("link").filter({ hasText: "B1 set" });
  await expect(row).toContainText("Resume · 3 / 10");
  await expect(page.getByRole("link", { name: "Resume · B1 set" })).toBeVisible();
  await checkScreen(page, "s15-resume");

  await row.click();
  await expect(progress).toHaveAttribute("aria-valuetext", "B1 set · 3 / 10");

  const other = await newPage(browser);
  await signIn(other, email, /\/today\/$/);
  await other.goto("/learn/practice/?set=B1");
  await expect(other.getByRole("progressbar", { name: "Set progress" })).toHaveAttribute("aria-valuetext", "B1 set · 3 / 10");

  await answerItem(page, "right");
  await nextInSet(page);
  await expect(progress).toHaveAttribute("aria-valuetext", "B1 set · 4 / 10");

  if (await other.getByRole("textbox").count()) await other.getByRole("textbox").fill("zzz");
  else await other.getByRole("radio").first().check();
  await other.getByRole("button", { name: "Check" }).click();
  await expect(other.getByText("Updated on another device.")).toBeVisible();
  await expect(other.getByRole("progressbar", { name: "Set progress" })).toHaveAttribute("aria-valuetext", "B1 set · 4 / 10");
  await other.context().close();
});
