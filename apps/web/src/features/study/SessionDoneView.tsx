"use client";

import { ButtonLink } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { StatTile } from "@/components/StatTile/StatTile";
import { usePracticeSets, useToday, type Today } from "@/platform/api/queries";
import { t, tPlural } from "@/platform/copy";
import { useFocusOnMount, useRedirect } from "@/platform/effects";
import { setHref } from "@/features/practice/sets";
import { PageError, SessionGate } from "@/features/session/SessionGate";
import styles from "./study.module.css";

export function SessionDoneView() {
  return <SessionGate page="app">{() => <SessionDoneContent />}</SessionGate>;
}

function SessionDoneContent() {
  const today = useToday();
  const summary = today.data?.finished?.summary;
  useRedirect(today.data && !summary ? "/today/" : null);
  return (
    <main className={styles.session}>
      <div className={styles.body}>
        {today.isError && !today.data && <PageError onRetry={() => void today.refetch()} />}
        {today.data && summary ? <Summary today={today.data} summary={summary} /> : !today.isError && <Skeleton label={t("common.loading")} shape="page" />}
      </div>
    </main>
  );
}

type SummaryData = NonNullable<NonNullable<Today["finished"]>["summary"]>;
type TenseSummary = NonNullable<SummaryData["tense"]>;

export function tenseLines(tense: TenseSummary): string[] {
  const { title, practice, opened } = tense;
  if (!practice) return [t("today.sessionDone.tense", { title, step: tense.unit_step })];
  if (!practice.passed) return [t("today.sessionDone.tenseScore", { title, right: practice.right, total: practice.total })];
  return [t("today.sessionDone.tensePassed", { title }), ...(opened ? [t("today.sessionDone.unitOpened", { title: opened.title })] : [])];
}

function Summary({ today, summary }: { today: Today; summary: SummaryData }) {
  const headingRef = useFocusOnMount<HTMLHeadingElement>();
  const { streak_days: streak, week_done: week } = today.habit;
  const practice = summary.practice ? [t("today.sessionDone.practice", { right: summary.practice.right, total: summary.practice.total })] : [];
  const tense = summary.tense ? tenseLines(summary.tense) : [];
  const warmedUp = summary.total > 0;
  const lines = warmedUp ? [...tense, ...practice] : [...practice, ...tense];
  const freeze = summary.freeze_earned ? [t("today.sessionDone.freezeEarned")] : [];
  const listed = [...(warmedUp ? lines : lines.slice(1)), ...freeze];
  return (
    <div className={styles.summary}>
      <p className={styles.kicker}>
        {summary.minutes_spent === null ? t("today.sessionDone.kickerPlain") : t("today.sessionDone.kicker", { minutes: summary.minutes_spent })}
      </p>
      <div className={styles.scoreBlock}>
        <h1 ref={headingRef} tabIndex={-1} className={warmedUp ? styles.score : styles.tenseTitle}>
          {warmedUp ? t("today.sessionDone.score", { right: summary.right, total: summary.total }) : lines[0]}
        </h1>
        {warmedUp && <p className={styles.cheer}>{t(summary.misses.length > 0 ? "today.sessionDone.cheer.misses" : "today.sessionDone.cheer.clean")}</p>}
      </div>
      {listed.length > 0 && (
        <ul className={styles.tenseLines}>
          {listed.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      )}
      <div className={styles.tiles}>
        <StatTile label={t("today.sessionDone.streak")} value={tPlural("today.sessionDone.days", streak, { days: streak })} />
        <StatTile label={t("today.sessionDone.week")} value={t("today.sessionDone.weekValue", { done: week })} />
      </div>
      {summary.topics.length > 0 && (
        <section aria-labelledby="by-topic" className={styles.panel}>
          <h2 id="by-topic" className={styles.sectionTitle}>
            {t("today.sessionDone.byTopic")}
          </h2>
          <ul className={styles.topics}>
            {summary.topics.map((topic) => (
              <li key={topic.name} className={styles.topic}>
                <span className={styles.topicName}>{topic.name}</span>
                <span role="img" aria-label={t("today.sessionDone.strength", { strength: topic.strength })} className={styles.pips}>
                  {[1, 2, 3, 4, 5].map((pip) => (
                    <i key={pip} className={pip <= topic.strength ? styles.pipOn : styles.pip} />
                  ))}
                </span>
                <span className={styles.topicLine}>
                  {tPlural("today.sessionDone.topicLine", topic.next_review_days, {
                    right: topic.right,
                    total: topic.total,
                    days: topic.next_review_days,
                  })}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
      {summary.misses.length > 0 && (
        <section aria-labelledby="misses" className={styles.misses}>
          <h2 id="misses" className={styles.sectionTitle}>
            {t("today.sessionDone.misses")}
          </h2>
          {summary.misses.map((miss) => (
            <div key={miss.term} className={styles.miss}>
              <span className={styles.missTerm}>{miss.term}</span>
              <span lang="vi" className={styles.missMeaning}>
                {miss.meaning_vi}
              </span>
            </div>
          ))}
        </section>
      )}
      <p className={styles.tomorrow}>{tPlural("today.sessionDone.tomorrow", summary.tomorrow_due, { due: summary.tomorrow_due })}</p>
      <DockedAction>
        <MissesLink />
        <ButtonLink href="/today/" block>
          {t("today.sessionDone.back")}
        </ButtonLink>
      </DockedAction>
    </div>
  );
}

function MissesLink() {
  const sets = usePracticeSets();
  const count = sets.data?.missed.questions ?? 0;
  if (count === 0) return null;
  return (
    <ButtonLink href={setHref("missed")} variant="secondary" block>
      {tPlural("practice.result.misses", count, { count })}
    </ButtonLink>
  );
}
