import { checkScreen, expect, fixtureEmail, freshAccount, linkFrom, newPage, requestLink, test } from "./support";

test("A1 previewing the link does not sign in; Continue on another device does (A2, AC-10.12)", async ({ page, browser }) => {
  await page.clock.setFixedTime(new Date("2026-11-28T20:30:00+07:00"));
  const email = fixtureEmail(test.info(), "a1");
  await freshAccount(email);
  await requestLink(page, email);
  await checkScreen(page, "s12-check-inbox");

  const link = await linkFrom(email, "/auth/confirm/");
  await page.goto(link);
  await expect(page.getByRole("heading", { name: /^Continue to / })).toBeVisible();
  await expect(page.getByText(`Signing in as ${email}`)).toBeVisible();
  await checkScreen(page, "s12-confirm");

  await page.reload();
  await page.reload();
  await expect(page.getByRole("button", { name: "Continue" })).toBeEnabled();
  const me = await page.request.get("/api/me");
  expect(me.status()).toBe(401);

  const laptop = await newPage(browser);
  await laptop.goto(link);
  await laptop.getByRole("button", { name: "Continue" }).click();
  await expect(laptop).toHaveURL(/\/onboarding\/$/);
  await laptop.context().close();
});
