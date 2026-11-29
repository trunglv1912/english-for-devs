import { QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import type {
  Lesson,
  LibraryWord,
  Me,
  Options,
  PracticeAnswer,
  PracticeItem,
  PracticeRun,
  PhraseLibrary,
  PracticeSet,
  PracticeSets,
  ReviewCard,
  ReviewQueue,
  StudySession,
  TensePath,
  TenseUnit,
  Today,
  WarmUp,
} from "@/platform/api/queries";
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

export function lessonFixture(overrides: Partial<Lesson> = {}): Lesson {
  return {
    rule_en: "Use the past simple for finished actions at a stated past time.",
    rule_vi: "Dùng cho việc đã xong tại thời điểm xác định.",
    form: ["verb-ed / irregular past", "didn't + verb"],
    examples: ["I fixed the login bug yesterday.", "We shipped the release last week."],
    mistakes: [
      { wrong: "I fix the bug yesterday.", right: "I fixed the bug yesterday.", why_vi: "Có yesterday → dùng quá khứ." },
      { wrong: "I didn't fixed it.", right: "I didn't fix it.", why_vi: "Sau didn't dùng nguyên mẫu." },
    ],
    pairs: [{ teammate: "Fixed the bug, deployed.", client: "We fixed the issue and deployed the update." }],
    ...overrides,
  };
}

export function tenseUnitFixture(overrides: Partial<TenseUnit> = {}): TenseUnit {
  return {
    id: "A2-T-01",
    level: "A2",
    number: 1,
    title: "Past Simple",
    goal: "Say what you did yesterday.",
    state: "current",
    step: 1,
    steps: [
      { n: 1, key: "concept", done: false },
      { n: 2, key: "examples", done: false },
      { n: 3, key: "practice", done: false },
      { n: 4, key: "use", done: false },
    ],
    lesson: lessonFixture(),
    practice: { count: 3, passed: false, fails: 0, best: null, run: null },
    use: { prompt: "Tell a teammate what you shipped yesterday.", seen: false },
    unlock: { practice_ok: false, real_use_ok: false, next: { id: "A2-T-02", title: "Past Continuous" } },
    ...overrides,
  };
}

export function pathFixture(overrides: Partial<TensePath> = {}): TensePath {
  return {
    done: 0,
    total: 3,
    current: "A2-T-01",
    units: [
      { id: "A2-T-01", level: "A2", number: 1, title: "Past Simple", state: "current", step: 1 },
      { id: "A2-T-02", level: "A2", number: 2, title: "Past Continuous", state: "locked", step: null },
      { id: "A2-T-03", level: "A2", number: 3, title: "Future", state: "locked", step: null },
    ],
    ...overrides,
  };
}

export const chooseItem: PracticeItem = {
  id: "A2-T-01-P1",
  type: "choose",
  prompt: "We ___ the fix last night.",
  source: null,
  options: ["ship", "shipped", "shipping"],
  audience: null,
};

export const rewriteItem: PracticeItem = {
  id: "A2-T-01-P3",
  type: "rewrite",
  prompt: "Yesterday I deploy the new version.",
  source: null,
  options: [],
  audience: null,
};

export function runFixture(overrides: Partial<PracticeRun> = {}): PracticeRun {
  return {
    id: "00000000-0000-4000-8000-0000000000d1",
    kind: "unit",
    ref: "A2-T-01",
    status: "active",
    total: 2,
    done: 0,
    right: 0,
    position: 1,
    item: chooseItem,
    pending: null,
    ...overrides,
  };
}

export function practiceAnswerFixture(overrides: Partial<PracticeAnswer> = {}): PracticeAnswer {
  return {
    id: "00000000-0000-4000-8000-0000000000b1",
    item_id: chooseItem.id,
    outcome: "right",
    yours: "shipped",
    sentence: "We shipped the fix last night.",
    why_vi: "Có last night → dùng quá khứ.",
    rule_en: "Use the past simple for finished actions.",
    ...overrides,
  };
}

export function libraryWordFixture(overrides: Partial<LibraryWord> = {}): LibraryWord {
  return {
    item_id: "A2-W-T1-01",
    topic: "Bugs and testing",
    level: "A2",
    term: "bug",
    pos: "noun",
    meaning_vi: "lỗi phần mềm",
    example: "I found a bug in the login form.",
    collocations: ["find a bug", "fix a bug"],
    register: "neutral",
    source: "starter",
    state: "due",
    card_id: "00000000-0000-4000-8000-0000000000c1",
    strength: 2,
    next_review_days: 0,
    seen: 3,
    lapses: 1,
    ...overrides,
  };
}

export const pausedWord = libraryWordFixture({
  item_id: "A2-W-T1-05",
  term: "screenshot",
  meaning_vi: "ảnh chụp màn hình",
  example: "Can you attach a screenshot?",
  state: "paused",
  card_id: "00000000-0000-4000-8000-0000000000c2",
  strength: 1,
  next_review_days: null,
  lapses: 6,
});

export const newWord = libraryWordFixture({
  item_id: "A2-W-T2-01",
  topic: "Meetings",
  term: "agenda",
  meaning_vi: "chương trình họp",
  example: "I'll share the agenda.",
  state: "new",
  card_id: null,
  strength: null,
  next_review_days: null,
  seen: 0,
  lapses: 0,
});

export function libraryFixture(overrides: Partial<PhraseLibrary> = {}): PhraseLibrary {
  return {
    total: 3,
    started: 2,
    due: 1,
    paused: 1,
    topics: [
      { name: "Bugs and testing", words: 2, due: 1 },
      { name: "Meetings", words: 1, due: 0 },
    ],
    words: [libraryWordFixture(), pausedWord, newWord],
    more: false,
    ...overrides,
  };
}

export function queueFixture(overrides: Partial<ReviewQueue> = {}): ReviewQueue {
  return { topic: null, due: 1, due_total: 1, cards: [cardFixture({ seen: 3 })], suggestion: null, next_due_days: null, paused: null, ...overrides };
}
export function practiceSetFixture(overrides: Partial<PracticeSet> = {}): PracticeSet {
  return { id: "A2", kind: "level", level: "A2", skills: ["tense", "pattern"], questions: 10, minutes: 5, run: null, ...overrides };
}

export function practiceSetsFixture(overrides: Partial<PracticeSets> = {}): PracticeSets {
  return {
    missed: practiceSetFixture({ id: "missed", kind: "missed", level: null, skills: ["tense"], questions: 3, minutes: 2 }),
    sets: [practiceSetFixture({ id: "A1", level: "A1" }), practiceSetFixture(), practiceSetFixture({ id: "C1", level: "C1", questions: 7, minutes: 4 })],
    ...overrides,
  };
}
