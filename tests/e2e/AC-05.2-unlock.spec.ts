import { answer, checkScreen, EVENING, expect, nextQuestion, onboardedUser, openTenses, passUnitOne, seedProgress, test, UNIT_ONE, type Page } from "./support";

async function openPath(page: Page) {
  if (test.info().project.name === "phone") {
    await page.locator("summary").filter({ visible: true }).click();
    return page.locator("details");
  }
  return page.getByRole("complementary");
}

test("AC-05.2 a pass opens unit 2 in the path and says real use is still missing (L4)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "ac052");
  await openTenses(page);
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByRole("button", { name: "Practise this · 3 questions" }).click();
  await passUnitOne(page);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByText("Practice passed. Real use: not yet. Try it in a real message.")).toBeVisible();

  const path = await openPath(page);
  await expect(path.getByText("Your path · 0 / 21 done")).toBeVisible();
  const second = path.getByRole("link", { name: /^2\. Past Continuous/ });
  await expect(second).toContainText("Open");
  await expect(path.getByRole("link", { name: /^1\./ })).toContainText("In progress · step 4 of 4");
  await expect(path.getByText("3. Future: going to and will")).toBeVisible();
  await expect(path.getByRole("link", { name: /^3\./ })).toHaveCount(0);
  await second.click();
  await expect(page).toHaveURL(/\?unit=A2-T-02$/);
  await expect(page.getByText("Unit 2 · A2 · step 1 of 4")).toBeVisible();
  if (test.info().project.name === "desktop") {
    expect(await page.evaluate(() => document.documentElement.scrollHeight - window.innerHeight)).toBeLessThanOrEqual(0);
  }
});

test("AC-05.3 a done unit can be reread and practised again, and a later fail keeps unit 2 open", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  const email = await onboardedUser(page, "ac053");
  seedProgress(email, 2);
  await page.goto("/learn/tenses/");
  await expect(page.getByText("Unit 3 · A2 · step 1 of 4")).toBeVisible();
  const path = await openPath(page);
  await expect(path.getByText("Your path · 2 / 21 done")).toBeVisible();
  if (test.info().project.name === "desktop") {
    const column = await path.evaluate((aside) => ({ own: aside.scrollHeight > aside.clientHeight, fits: aside.getBoundingClientRect().bottom <= window.innerHeight }));
    expect(column).toEqual({ own: true, fits: true });
    await expect(path.getByRole("link", { name: /^3\./ })).toBeInViewport();
  }
  await page.locator("main").evaluate((main) => main.scrollTo(0, main.scrollHeight));
  await checkScreen(page, "s05-path");

  await path.getByRole("link", { name: new RegExp(`^1\\. ${UNIT_ONE.title}`) }).click();
  await expect(page.getByText("Unit 1 · A2 · done")).toBeVisible();
  const steps = page.getByRole("list", { name: "Unit steps" });
  await expect(steps.getByRole("button")).toHaveCount(4);
  await steps.getByRole("button", { name: /^2 Dev examples/ }).click();
  await expect(page.getByRole("heading", { name: "Common mistakes" })).toBeVisible();
  await page.getByRole("button", { name: "Practise this · 3 questions" }).click();
  await answer(page, "ship", "Not quite");
  await nextQuestion(page);
  await answer(page, "writed", "Not quite");
  await nextQuestion(page);
  await answer(page, UNIT_ONE.rewrite, "Right");
  await page.getByRole("button", { name: "Finish" }).click();
  await expect(page.getByRole("heading", { name: "1 of 3 right" })).toBeFocused();

  await page.goto("/learn/tenses/?unit=A2-T-02");
  await expect(page.getByText("Unit 2 · A2 · done")).toBeVisible();
});
