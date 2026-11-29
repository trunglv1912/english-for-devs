import AxeBuilder from "@axe-core/playwright";
import { test as base, expect, type Browser, type Locator, type Page, type TestInfo } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { mkdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { BASE_URL, E2E_PROXY_SECRET, MAILPIT_API } from "./env";

const ROOT = join(__dirname, "..", "..");
const API_DIR = join(ROOT, "apps", "api");
const ARTIFACTS = join(ROOT, "tests", "e2e", "artifacts");

export function clientHeaders(): Record<string, string> {
  const octets = [...randomBytes(3)].map(String).join(".");
  return { "X-Client-IP": `10.${octets}`, "X-Origin-Auth": E2E_PROXY_SECRET };
}

export const test = base.extend({
  extraHTTPHeaders: async ({ extraHTTPHeaders }, use) => {
    await use({ ...extraHTTPHeaders, ...clientHeaders() });
  },
});

export { expect, type Locator, type Page };

export function uniqueEmail(tag: string): string {
  return `e2e-${tag}-${Date.now().toString(36)}-${randomBytes(3).toString("hex")}@example.com`;
}

export function fixtureEmail(info: TestInfo, tag: string): string {
  return `minh.tran+${tag}${info.project.name === "desktop" ? ".d" : ""}@example.com`;
}

function runApiScript(script: string, ...args: string[]): void {
  execFileSync("uv", ["run", "python", join(__dirname, script), ...args], {
    cwd: API_DIR,
    env: { ...process.env, PYTHONPATH: API_DIR, APP_ORIGIN: BASE_URL },
    stdio: "pipe",
  });
}

export function seedCards(email: string, count: number, dueInDays: number, lapses = 0): void {
  runApiScript("seed_cards.py", email, String(count), String(dueInDays), String(lapses));
}

export function seedProgress(email: string, done: number, fails = 0): void {
  runApiScript("seed_progress.py", email, String(done), String(fails));
}

export function seedHistory(email: string, daysAgo: string[]): void {
  runApiScript("seed_history.py", email, daysAgo.join(","));
}

export async function freshAccount(email: string): Promise<void> {
  runApiScript("reset_accounts.py", email);
  const query = encodeURIComponent(`to:"${email}"`);
  const cleared = await fetch(`${MAILPIT_API}/search?query=${query}`, { method: "DELETE" });
  expect(cleared.ok).toBe(true);
}

type MailSummary = { ID: string };
type MailMessage = { ID: string; Text: string; Subject: string };
type LinkPath = "/auth/confirm/" | "/account/delete/";

async function summariesTo(email: string): Promise<MailSummary[]> {
  const query = encodeURIComponent(`to:"${email}"`);
  return ((await (await fetch(`${MAILPIT_API}/search?query=${query}`)).json()) as { messages: MailSummary[] }).messages;
}

export async function mailIds(email: string): Promise<Set<string>> {
  return new Set((await summariesTo(email)).map((summary) => summary.ID));
}

async function newMail(email: string, matching: RegExp, seen: Set<string>): Promise<MailMessage> {
  for (let attempt = 0; attempt < 60; attempt++) {
    const fresh = (await summariesTo(email)).filter((summary) => !seen.has(summary.ID));
    const messages = await Promise.all(
      fresh.map(async (summary) => (await (await fetch(`${MAILPIT_API}/message/${summary.ID}`)).json()) as MailMessage),
    );
    const found = messages.find((message) => matching.test(message.Text));
    if (found) return found;
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  throw new Error(`no new mail for ${email} matching ${matching}`);
}

export async function latestMail(email: string, matching: RegExp = /./): Promise<MailMessage> {
  return newMail(email, matching, new Set());
}

function linkPattern(path: LinkPath): RegExp {
  return new RegExp(`${BASE_URL.replace(/[.]/g, "\\.")}${path.replace(/[/]/g, "\\/")}\\?t=[\\w-]+`);
}

export async function linkFrom(email: string, path: LinkPath, seen: Set<string> = new Set()): Promise<string> {
  const pattern = linkPattern(path);
  const match = pattern.exec((await newMail(email, pattern, seen)).Text);
  if (!match) throw new Error(`no ${path} link for ${email}`);
  return match[0];
}

export type ReminderLinks = { change: string; stop: string };

export async function remindTonight(email: string): Promise<ReminderLinks> {
  const seen = await mailIds(email);
  runApiScript("remind_tonight.py", email);
  const pattern = new RegExp(`${BASE_URL.replace(/[.]/g, "\\.")}\\/reminder\\/\\?t=[\\w.-]+(&stop=1)?`, "g");
  const text = (await newMail(email, /\/reminder\/\?t=/, seen)).Text;
  const links = [...text.matchAll(pattern)].map((match) => match[0]);
  const change = links.find((link) => !link.endsWith("&stop=1"));
  const stop = links.find((link) => link.endsWith("&stop=1"));
  if (!change || !stop) throw new Error(`no reminder links for ${email}`);
  return { change, stop };
}

export async function requestLink(page: Page, email: string): Promise<void> {
  await page.goto("/signin/");
  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("heading", { name: "Check your inbox" })).toBeVisible();
}

export async function signIn(page: Page, email: string, landing: RegExp): Promise<string> {
  const seen = await mailIds(email);
  await requestLink(page, email);
  const link = await linkFrom(email, "/auth/confirm/", seen);
  await page.goto(link);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page).toHaveURL(landing);
  return link;
}

export async function newUser(page: Page, tag: string): Promise<string> {
  const email = fixtureEmail(test.info(), tag);
  await freshAccount(email);
  await signIn(page, email, /\/onboarding\/$/);
  return email;
}

export async function onboardedUser(page: Page, tag: string): Promise<string> {
  const email = await newUser(page, tag);
  for (let step = 1; step <= 3; step++) await page.getByRole("button", { name: "Skip" }).click();
  await page.getByRole("button", { name: "Start" }).click();
  await expect(page).toHaveURL(/\/today\/$/);
  return email;
}

export const EVENING = new Date("2026-11-28T20:30:00+07:00");

export async function startSession(page: Page): Promise<void> {
  await page.getByRole("button", { name: /^Start · about \d+ min$/ }).click();
  await expect(page).toHaveURL(/\/session\/$/);
  await expect(page.getByRole("button", { name: "Reveal" })).toBeVisible();
}

export type Rated = { term: string; meaning: string };

export async function rate(page: Page, rating: "Again" | "Hard" | "Good" | "Easy"): Promise<Rated> {
  await page.getByRole("button", { name: "Reveal" }).click();
  const answer = page.getByRole("status", { name: "Answer" });
  const rated = {
    term: (await answer.locator("span span").first().textContent()) ?? "",
    meaning: (await answer.locator('[lang="vi"]').textContent()) ?? "",
  };
  await page.getByRole("button", { name: new RegExp(`^${rating} · `) }).click();
  await expect(answer).toBeHidden();
  return rated;
}

export async function finishWarmUp(page: Page): Promise<void> {
  await expect(page.getByRole("heading", { name: "Warm-up done" })).toBeVisible();
  await page.getByRole("button", { name: "Next: Tense path" }).filter({ visible: true }).click();
  await expect(page.getByRole("heading", { level: 1 })).toBeFocused();
}

export async function finishTenseStep(page: Page): Promise<void> {
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("heading", { name: "Step done" })).toBeFocused();
  await page.getByRole("button", { name: "Next: Practice set" }).filter({ visible: true }).click();
  await expect(page.getByRole("button", { name: "Check" })).toBeVisible();
}

export async function finishPracticeStep(page: Page, outcome: (index: number, returned: boolean) => Outcome = () => "right"): Promise<void> {
  await playSet(page, outcome);
  await expect(page.getByRole("heading", { name: "Set done" })).toBeFocused();
  await page.getByRole("button", { name: "Finish" }).filter({ visible: true }).click();
  await expect(page).toHaveURL(/\/session\/done\/$/);
}

export async function finishSession(page: Page): Promise<void> {
  await finishWarmUp(page);
  await finishTenseStep(page);
  await finishPracticeStep(page);
}

export const UNIT_ONE = {
  title: "Past Simple: regular and irregular",
  choose: "shipped",
  fill: "wrote",
  rewrite: "Yesterday I deployed the new version.",
  rewriteAlso: "I deployed the new version yesterday.",
};

export async function openTenses(page: Page): Promise<void> {
  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Learn" }).click();
  await expect(page).toHaveURL(/\/learn\/tenses\/$/);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
}

export async function answer(page: Page, text: string, outcome: string | RegExp): Promise<void> {
  await expect(page.getByRole("button", { name: "Check" })).toBeVisible();
  const choice = page.getByRole("radio", { name: text, exact: true });
  if (await choice.count()) await choice.check();
  else await page.getByRole("textbox").fill(text);
  await page.getByRole("button", { name: "Check" }).click();
  await expect(page.getByRole("status").filter({ hasText: outcome }).first()).toBeFocused();
}

export async function nextQuestion(page: Page): Promise<void> {
  await page.getByRole("button", { name: "Next" }).click();
  await expect(page.locator("form p[tabindex='-1']")).toBeFocused();
}

export async function passUnitOne(page: Page): Promise<void> {
  await answer(page, UNIT_ONE.choose, "Right");
  await nextQuestion(page);
  await answer(page, UNIT_ONE.fill, "Right");
  await nextQuestion(page);
  await answer(page, UNIT_ONE.rewrite, "Right");
  await page.getByRole("button", { name: "Finish" }).click();
  await expect(page.getByRole("heading", { name: "3 of 3 right" })).toBeFocused();
}

type PackItem = { id: string; type: "choose" | "fill" | "rewrite"; prompt: string; source?: string; options?: string[]; answer: string; accept: string[] };
export type Outcome = "right" | "wrong" | "also";

const PACK: PackItem[] = JSON.parse(readFileSync(join(ROOT, "content", "content", "practice.json"), "utf8"));
const squash = (text: string) => text.replace(/___/g, "").replace(/\s+/g, "");

export async function shownItem(page: Page): Promise<PackItem> {
  await expect(page.getByRole("button", { name: "Check" })).toBeVisible();
  const texts = await page.locator("form section p").allTextContents();
  const key = squash(texts.join(""));
  const item = PACK.find((candidate) => squash(candidate.prompt + (candidate.source ?? "")) === key);
  if (!item) throw new Error(`no pack item for ${key}`);
  return item;
}

function typed(item: PackItem, outcome: Outcome): string {
  if (outcome === "right") return item.answer;
  if (outcome === "also") return item.accept[0] ?? item.answer;
  if (item.type === "choose") return item.options?.find((option) => option !== item.answer) ?? "";
  return "zzz";
}

export async function answerItem(page: Page, outcome: Outcome): Promise<PackItem> {
  await expect(page.getByRole("button", { name: "Check" })).toBeVisible();
  const item = await shownItem(page);
  const text = typed(item, outcome);
  if (item.type === "choose") await page.getByRole("radio", { name: text, exact: true }).check();
  else await page.getByRole("textbox").fill(text);
  await page.getByRole("button", { name: "Check" }).click();
  const after = page.locator("form").getByRole("button", { name: /^(Next|Finish|See result|Not yet)$/ }).filter({ visible: true });
  await expect(after.first()).toBeVisible();
  if (await page.getByRole("button", { name: "Not yet" }).count()) {
    await page.getByRole("button", { name: outcome === "wrong" ? "Not yet" : "Mine matches" }).click();
  }
  return item;
}

export async function nextInSet(page: Page): Promise<boolean> {
  const button = page.locator("form").getByRole("button", { name: /^(Next|Finish|See result)$/ }).filter({ visible: true }).first();
  const label = await button.textContent();
  await button.click();
  if (label !== "Next") return false;
  await expect(page.locator("form p[tabindex='-1']")).toBeFocused();
  return true;
}

export async function playSet(page: Page, outcome: (index: number, returned: boolean) => Outcome): Promise<number> {
  let index = 0;
  for (;;) {
    const returned = (await page.getByText("You missed this one earlier. Try it again.").count()) > 0;
    await answerItem(page, outcome(index, returned));
    index += 1;
    if (!(await nextInSet(page))) return index;
  }
}

export async function newPage(browser: Browser): Promise<Page> {
  const context = await browser.newContext({ extraHTTPHeaders: clientHeaders() });
  return context.newPage();
}

export async function checkScreen(page: Page, screen: string): Promise<void> {
  await page.evaluate(() => document.fonts.ready);
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  const blocking = results.violations.filter((violation) => violation.impact === "serious" || violation.impact === "critical");
  expect(blocking.map((violation) => `${violation.id}: ${violation.nodes.map((node) => node.target.join(" ")).join(", ")}`)).toEqual([]);
  await page.mouse.move(0, 0);
  const viewport = page.viewportSize() ?? { width: 0, height: 0 };
  mkdirSync(ARTIFACTS, { recursive: true });
  const path = join(ARTIFACTS, `${screen}-${viewport.width}.png`);
  if (await page.locator("dialog[open]").count()) {
    await page.screenshot({ path, animations: "disabled", caret: "hide" });
    return;
  }
  // WHY: fullPage stitching paints fixed elements (the phone tab bar) mid-page; a viewport as tall as the page keeps them at the bottom.
  const height = await page.evaluate(() => document.documentElement.scrollHeight);
  await page.setViewportSize({ width: viewport.width, height: Math.max(height, viewport.height) });
  await page.screenshot({ path, animations: "disabled", caret: "hide" });
  await page.setViewportSize(viewport);
}

export async function openPhrases(page: Page, query = ""): Promise<void> {
  await page.goto(`/learn/phrases/${query}`);
  await expect(page.getByRole("heading", { level: 1, name: "Phrases" })).toBeVisible();
}

export async function warmUpCount(page: Page): Promise<number> {
  const line = page.getByText(/^Warm-up · \d+ phrases?$/);
  await expect(line).toBeVisible();
  return Number(/\d+/.exec((await line.textContent()) ?? "")?.[0]);
}

type RatingName = "Again" | "Hard" | "Good" | "Easy";

export async function revealAndRate(page: Page, pick: (term: string) => RatingName): Promise<string> {
  await page.getByRole("button", { name: "Reveal" }).click();
  const answer = page.getByRole("status", { name: "Answer" });
  const term = (await answer.locator("span span").first().textContent()) ?? "";
  await page.getByRole("button", { name: new RegExp(`^${pick(term)} · `) }).click();
  await expect(answer).toBeHidden();
  return term;
}

export function wordCards(page: Page): Locator {
  return page.getByRole("tabpanel").getByRole("listitem");
}
