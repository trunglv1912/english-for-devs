import type { Choice } from "@/components/Choice/Choice";
import type { Options } from "@/platform/api/queries";
import { t, tOr } from "@/platform/copy";

type Keyed = Options["roles"][number];

export const NO_REMINDER = "none";

export function keyedChoices(options: Keyed[]): Choice[] {
  return options.map((option) => ({
    value: option.id,
    label: tOr(option.label_key, option.id),
    hint: option.hint_key ? tOr(option.hint_key, "") : null,
  }));
}

export function languageChoices(options: Options): Choice[] {
  return options.explanation_languages.map((language) => ({ value: language.id, label: language.label, lang: language.lang }));
}

export function minuteChoices(options: Options, withHints: boolean): Choice[] {
  return options.session_minutes.map((minutes) => ({
    value: String(minutes),
    label: t("onboarding.length.minutes", { minutes }),
    hint: withHints ? tOr(`onboarding.length.${minutes}.hint`, "") : null,
  }));
}

export function reminderChoices(options: Options): Choice[] {
  return options.reminder_times.map((time) => ({
    value: time ?? NO_REMINDER,
    label: time ?? t("onboarding.reminder.none"),
  }));
}

export function reminderValue(choice: string): string | null {
  return choice === NO_REMINDER ? null : choice;
}
