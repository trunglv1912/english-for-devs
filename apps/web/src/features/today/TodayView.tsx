"use client";

import { t } from "@/platform/copy";
import { dayPart } from "@/platform/format";
import { ReadyList } from "@/features/onboarding/OnboardingView";
import { AppPage } from "@/features/session/AppPage";
import styles from "./today.module.css";

const GREETING = {
  morning: "today.greeting.morning",
  afternoon: "today.greeting.afternoon",
  evening: "today.greeting.evening",
} as const;

export function TodayView() {
  return (
    <AppPage section="today">
      {(me) => (
        <>
          <h1 className={styles.title}>{t(GREETING[dayPart()])}</h1>
          <section className={styles.card} aria-labelledby="ready-title">
            <div className={styles.cardHead}>
              <h2 id="ready-title" className={styles.cardTitle}>
                {t("today.ready.title")}
              </h2>
              <span className={styles.meta}>{t("today.ready.summary", { minutes: me.settings.session_minutes })}</span>
            </div>
            <ReadyList />
            <p className={styles.muted}>{t("today.ready.soon")}</p>
          </section>
        </>
      )}
    </AppPage>
  );
}
