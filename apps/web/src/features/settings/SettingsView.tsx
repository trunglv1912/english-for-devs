"use client";

import { Segmented } from "@/components/Choice/Choice";
import { SelectField } from "@/components/Field/Field";
import { Loading } from "@/components/Status/Status";
import { useOptions, type Me, type Options } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { applyAppearance, isAppearance } from "@/platform/theme";
import { keyedChoices, languageChoices, minuteChoices, reminderChoices, reminderValue, NO_REMINDER } from "@/features/session/options";
import { AppPage } from "@/features/session/AppPage";
import { PageError } from "@/features/session/SessionGate";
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
          <SettingsSections me={me} />
        </>
      )}
    </AppPage>
  );
}

function SettingsSections({ me }: { me: Me }) {
  const options = useOptions();
  if (options.isError) return <PageError onRetry={() => void options.refetch()} />;
  if (!options.data) return <Loading label={t("common.loading")} />;
  return <SettingsForm me={me} options={options.data} />;
}

export function SettingsForm({ me, options }: { me: Me; options: Options }) {
  const { status, say } = useStatus();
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
          onChange={(event) => save.mutate({ section: "language", patch: { explanation_lang: event.target.value } })}
        />
        <Segmented
          legend={t("settings.appearance.label")}
          choices={appearanceChoices}
          value={settings.appearance}
          onChange={(appearance) => {
            if (isAppearance(appearance)) applyAppearance(appearance);
            save.mutate({ section: "language", patch: { appearance } });
          }}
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
          onChange={(event) => save.mutate({ section: "work", patch: { role: event.target.value } })}
        />
        <SelectField
          inline
          label={t("settings.goal.label")}
          options={keyedChoices(options.goals)}
          value={settings.goal}
          onChange={(event) => save.mutate({ section: "work", patch: { goal: event.target.value } })}
        />
      </Section>

      <Section id="session" title="settings.session.title" status={status}>
        <SelectField
          inline
          label={t("settings.session.length")}
          options={minuteChoices(options, false)}
          value={String(settings.session_minutes)}
          onChange={(event) => save.mutate({ section: "session", patch: { session_minutes: Number(event.target.value) } })}
        />
        <SelectField
          inline
          label={t("settings.session.reminder")}
          options={reminderChoices(options)}
          value={settings.reminder_time ?? NO_REMINDER}
          onChange={(event) => save.mutate({ section: "session", patch: { reminder_time: reminderValue(event.target.value) } })}
        />
        <SelectField
          inline
          label={t("settings.session.phrases")}
          hint={t("settings.session.phrasesHint")}
          options={phraseChoices}
          value={String(settings.new_phrases_per_day)}
          onChange={(event) => save.mutate({ section: "session", patch: { new_phrases_per_day: Number(event.target.value) } })}
        />
      </Section>

      <TeachersSection status={status} say={say} />
      <PrivacySection me={me} status={status} say={say} onKeepOriginal={(keep_original) => save.mutate({ section: "privacy", patch: { keep_original } })} />
      <AccountSection me={me} status={status} say={say} />
    </>
  );
}
