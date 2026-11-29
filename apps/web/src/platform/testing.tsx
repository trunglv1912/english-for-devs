import { QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import type { Me, Options, ReviewCard, StudySession, Today, WarmUp } from "@/platform/api/queries";
import { createQueryClient } from "@/platform/query";

export function renderWithClient(ui: ReactElement) {
  const client = createQueryClient();
  return { ...render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>), client };
}

export const optionsFixture: Options = {
  explanation_languages: [
    { id: "vi", label: "Tiếng Việt", lang: "vi" },
    { id: "en", label: "English only", lang: "en" },
  ],
  industries: [{ id: "software", label_key: "settings.industry.software", hint_key: null }],
  roles: [
    { id: "software_engineer", label_key: "onboarding.role.softwareEngineer", hint_key: "onboarding.role.softwareEngineer.hint" },
    { id: "qa_engineer", label_key: "onboarding.role.qaEngineer", hint_key: "onboarding.role.qaEngineer.hint" },
    { id: "tech_lead", label_key: "onboarding.role.techLead", hint_key: "onboarding.role.techLead.hint" },
    { id: "pm_ba", label_key: "onboarding.role.pmBa", hint_key: "onboarding.role.pmBa.hint" },
    { id: "other", label_key: "onboarding.role.other", hint_key: "onboarding.role.other.hint" },
  ],
  goals: [
    { id: "clients", label_key: "onboarding.goal.clients", hint_key: "onboarding.goal.clients.hint" },
    { id: "team_messages", label_key: "onboarding.goal.teamMessages", hint_key: "onboarding.goal.teamMessages.hint" },
    { id: "meetings", label_key: "onboarding.goal.meetings", hint_key: "onboarding.goal.meetings.hint" },
    { id: "career", label_key: "onboarding.goal.career", hint_key: "onboarding.goal.career.hint" },
  ],
  session_minutes: [10, 20],
  reminder_times: ["20:30", "21:00", "21:30", null],
  new_phrases_per_day: [5, 10, 20],
  appearances: [
    { id: "system", label_key: "settings.appearance.system", hint_key: null },
    { id: "light", label_key: "settings.appearance.light", hint_key: null },
    { id: "dark", label_key: "settings.appearance.dark", hint_key: null },
  ],
  defaults: {
    explanation_lang: "vi",
    industry: "software",
    role: "software_engineer",
    goal: "clients",
    session_minutes: 10,
    reminder_time: "21:00",
    new_phrases_per_day: 10,
    appearance: "system",
    keep_original: false,
    timezone: "Asia/Ho_Chi_Minh",
  },
};

export function meFixture(overrides: Partial<Me> = {}): Me {
  return {
    id: "00000000-0000-4000-8000-000000000001",
    email: "minh.tran@example.com",
    onboarding: { step: 1, done: false },
    settings: { ...optionsFixture.defaults, role_other: null },
    deletion: null,
    ...overrides,
  };
}

export function cardFixture(overrides: Partial<ReviewCard> = {}): ReviewCard {
  return {
    id: "00000000-0000-4000-8000-0000000000c1",
    item_id: "A2-W-T1-01",
    topic: "Bugs and testing",
    direction: "recognise",
    term: "bug",
    pos: "noun",
    meaning_vi: "lỗi phần mềm",
    example: "I found a bug in the login form.",
    collocations: ["find a bug", "fix a bug"],
    register: "neutral",
    source: "starter",
    seen: 0,
    intervals: { again: 1, hard: 1, good: 2, easy: 8 },
    returns: false,
    ...overrides,
  };
}

export const secondCard = cardFixture({
  id: "00000000-0000-4000-8000-0000000000c2",
  item_id: "A2-W-T1-05",
  direction: "produce",
  term: "screenshot",
  meaning_vi: "ảnh chụp màn hình",
  example: "Can you attach a screenshot?",
  collocations: ["take a screenshot"],
  seen: 1,
});

export function warmUpFixture(cards: ReviewCard[] = [cardFixture(), secondCard], total = 2): WarmUp {
  return { total, done: total - cards.length, cards };
}

export function sessionFixture(overrides: Partial<StudySession> = {}): StudySession {
  return {
    id: "00000000-0000-4000-8000-0000000000a1",
    study_day: "2026-11-28",
    minutes: 10,
    status: "active",
    started_at: "2026-11-28T13:30:00Z",
    finished_at: null,
    current: 1,
    minutes_left: 2,
    steps: [{ position: 1, kind: "warm_up", status: "pending", minutes: 2, total: 2, done: 0 }],
    summary: null,
    ...overrides,
  };
}

export function todayFixture(overrides: Partial<Today> = {}): Today {
  return {
    study_day: "2026-11-28",
    habit: { streak_days: 12, week_done: 5, strip: [true, true, false, true, true, true, true, true, true, false, true, true, true, true] },
    plan: { minutes: 2, steps: [{ kind: "warm_up", minutes: 2, count: 6, due: 4, fresh: 2, topics: ["Bugs and testing", "Meetings"] }] },
    catch_up: null,
    active: null,
    finished: null,
    ...overrides,
  };
}
