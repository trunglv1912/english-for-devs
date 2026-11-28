import { QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import type { Me, Options } from "@/platform/api/queries";
import { createQueryClient } from "@/platform/query";

export function renderWithClient(ui: ReactElement) {
  return render(<QueryClientProvider client={createQueryClient()}>{ui}</QueryClientProvider>);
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
