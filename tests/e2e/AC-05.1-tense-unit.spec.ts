import { answer, checkScreen, EVENING, expect, nextQuestion, onboardedUser, openTenses, passUnitOne, test, UNIT_ONE } from "./support";

test("AC-05.1 a new learner walks unit 1 through concept, examples, guided practice and real use (L10, BR-29, X10)", async ({ page }) => {
  await page.clock.setFixedTime(EVENING);
  await onboardedUser(page, "ac051");
  await openTenses(page);

  await expect(page.getByRole("navigation", { name: "Learn" }).getByRole("link", { name: "Tenses" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByText("Unit 1 · A2 · step 1 of 4")).toBeVisible();
  await expect(page.getByRole("heading", { level: 1, name: UNIT_ONE.title })).toBeVisible();
  const steps = page.getByRole("list", { name: "Unit steps" });
  await expect(steps.getByRole("listitem")).toHaveText(["1 Concept", "2 Dev examples", "3 Guided practice", "4 Use it for real"]);
  const lesson = page.getByRole("article", { name: `Lesson: ${UNIT_ONE.title}` });
  await expect(lesson.getByText("Key rule", { exact: true })).toBeVisible();
  await expect(lesson.getByText("Watch out", { exact: true })).toBeVisible();
  await expect(lesson.locator('p[lang="vi"]')).toBeVisible();
  await expect(page.getByText("Unit 2 opens when you score 80% or more in practice.")).toBeVisible();
  await checkScreen(page, "s05-unit-concept");

  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByText("Unit 1 · A2 · step 2 of 4")).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toBeFocused();
  await expect(steps.getByRole("listitem").first()).toHaveText("1 Concept, done");
  await expect(page.getByRole("heading", { name: "Examples" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Common mistakes" })).toBeVisible();
  await checkScreen(page, "s05-unit-examples");

  await page.getByRole("button", { name: "Practise this · 3 questions" }).click();
  await expect(page.getByRole("progressbar", { name: "Set progress" })).toHaveAttribute("aria-valuetext", "1 / 3");
  await expect(page.getByRole("radiogroup", { name: "Tap the right answer." }).getByRole("radio")).toHaveCount(3);
  await page.getByRole("radio", { name: UNIT_ONE.choose, exact: true }).check();
  await checkScreen(page, "s05-practice-choose");
  await page.getByRole("button", { name: "Check" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Right" })).toBeFocused();
  await nextQuestion(page);

  await answer(page, "write", "Not quite");
  const feedback = page.getByRole("status").filter({ hasText: "Not quite" });
  await expect(feedback.getByText("You wrote: write")).toBeVisible();
  await expect(feedback.getByText("Key rule:")).toBeVisible();
  await expect(feedback.locator('[lang="vi"]')).toBeVisible();
  await expect(page.getByLabel("Type the missing words")).toHaveAttribute("aria-invalid", "true");
  await checkScreen(page, "s05-practice-fill-wrong");
  await nextQuestion(page);

  await answer(page, UNIT_ONE.rewriteAlso, "Also correct");
  await expect(page.getByText(`You wrote: ${UNIT_ONE.rewriteAlso}`)).toBeVisible();
  await checkScreen(page, "s05-practice-also");
  await page.getByRole("button", { name: "Finish" }).click();

  await expect(page.getByRole("heading", { name: "2 of 3 right" })).toBeFocused();
  await expect(page.getByText("You need 80% to open the next unit.")).toBeVisible();
  await checkScreen(page, "s05-result-failed");

  await page.getByRole("button", { name: "Try again" }).click();
  await passUnitOne(page);
  await expect(page.getByText("Unit 2 is open.")).toBeVisible();
  await checkScreen(page, "s05-result-passed");

  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByText("Unit 1 · A2 · step 4 of 4")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Use it for real" })).toBeVisible();
  await expect(page.getByText("Practice passed. Real use: not yet. Try it in a real message.")).toBeVisible();
  await checkScreen(page, "s05-unit-use");

  await page.getByRole("button", { name: "Done", exact: true }).click();
  await expect(page.getByText("Unit 1 · A2 · done")).toBeVisible();
  await expect(page.getByRole("link", { name: "Continue" })).toHaveAttribute("href", /\?unit=A2-T-02$/);
  await expect(page).toHaveURL(/\?unit=A2-T-01$/);

  await page.getByRole("link", { name: "Continue" }).click();
  await expect(page.getByText("Unit 2 · A2 · step 1 of 4")).toBeVisible();
  await page.goBack();
  await expect(page.getByText("Unit 1 · A2 · done")).toBeVisible();
});
