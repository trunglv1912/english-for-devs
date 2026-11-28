"use client";

import { useState } from "react";
import { Segmented } from "@/components/Choice/Choice";
import { SelectField, TextField } from "@/components/Field/Field";
import type { Me, Options } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { keyedChoices, languageChoices, minuteChoices, reminderChoices, reminderValue, NO_REMINDER } from "@/features/session/options";
import { AppPage } from "@/features/session/AppPage";
import { OptionsGate } from "@/features/session/OptionsGate";
import { AccountSection } from "@/features/settings/AccountSection";
import { PrivacySection } from "@/features/settings/PrivacySection";
import { TeachersSection } from "@/features/settings/TeachersSection";
import { Section } from "@/features/settings/Section";
import { useSettingsSave, useStatus } from "@/features/settings/useSettingsSave";
import styles from "./settings.module.css";

export function SettingsView() {
  return (
    <AppPage section="settings">
      {(me) => (
        <>
          <h1 className={styles.title}>{t("settings.title")}</h1>
          <OptionsGate>{(options) => <SettingsForm me={me} options={options} />}</OptionsGate>
        </>
      )}
    </AppPage>
  );
}

const MAX_ROLE_OTHER = 80;

function RoleOther({ saved, onSave }: { saved: string; onSave: (value: string | null) => void }) {
  const [draft, setDraft] = useState(saved);
  return (
    <div className={styles.row}>
      <TextField
        label={t("onboarding.roleOther.label")}
        maxLength={MAX_ROLE_OTHER}
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
        onBlur={() => {
          const value = draft.trim();
          if (value !== saved) onSave(value || null);
        }}
      />
    </div>
  );
}

export function SettingsForm({ me, options }: { me: Me; options: Options }) {
  const { status, say, clear } = useStatus();
  const save = useSettingsSave(say);
  const settings = me.settings;
  const appearanceChoices = keyedChoices(options.appearances);
  const phraseChoices = options.new_phrases_per_day.map((count) => ({ value: String(count), label: String(count) }));

  return (
    <>
      <Section id="language" title="settings.language.title" status={status}>
        <SelectField
          inline
          label={t("settings.language.label")}
          hint={t("settings.language.hint")}
          options={languageChoices(options)}
          value={settings.explanation_lang}
          onChange={(event) => save("language", { explanation_lang: event.target.value })}
        />
        <Segmented
          legend={t("settings.appearance.label")}
          choices={appearanceChoices}
          value={settings.appearance}
          onChange={(appearance) => save("language", { appearance })}
        />
      </Section>

      <Section id="work" title="settings.work.title" hint="settings.work.hint" status={status}>
        <div className={styles.row}>
          <span className={styles.rowText}>
            <span className={styles.rowLabel}>{t("settings.industry.label")}</span>
            <span className={styles.rowHint}>{t("settings.industry.hint")}</span>
          </span>
          <span className={styles.pill}>{keyedChoices(options.industries).find((choice) => choice.value === settings.industry)?.label}</span>
        </div>
        <SelectField
          inline
          label={t("settings.role.label")}
          options={keyedChoices(options.roles)}
          value={settings.role}
          onChange={(event) => save("work", { role: event.target.value })}
        />
        {settings.role === "other" && (
          <RoleOther saved={settings.role_other ?? ""} onSave={(role_other) => save("work", { role_other })} />
        )}
        <SelectField
          inline
          label={t("settings.goal.label")}
          options={keyedChoices(options.goals)}
          value={settings.goal}
          onChange={(event) => save("work", { goal: event.target.value })}
        />
      </Section>

      <Section id="session" title="settings.session.title" status={status}>
        <SelectField
          inline
          label={t("settings.session.length")}
          options={minuteChoices(options, false)}
          value={String(settings.session_minutes)}
          onChange={(event) => save("session", { session_minutes: Number(event.target.value) })}
        />
        <SelectField
          inline
          label={t("settings.session.reminder")}
          options={reminderChoices(options)}
          value={settings.reminder_time ?? NO_REMINDER}
          onChange={(event) => save("session", { reminder_time: reminderValue(event.target.value) })}
        />
        <SelectField
          inline
          label={t("settings.session.phrases")}
          hint={t("settings.session.phrasesHint")}
          options={phraseChoices}
          value={String(settings.new_phrases_per_day)}
          onChange={(event) => save("session", { new_phrases_per_day: Number(event.target.value) })}
        />
      </Section>

      <TeachersSection status={status} say={say} clear={clear} />
      <PrivacySection keepOriginal={settings.keep_original} status={status} say={say} onKeepOriginal={(keep_original) => save("privacy", { keep_original })} />
      <AccountSection me={me} status={status} say={say} />
    </>
  );
}
