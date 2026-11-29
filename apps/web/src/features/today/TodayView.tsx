"use client";

import Link from "next/link";
import { Button, ButtonLink } from "@/components/Button/Button";
import { Segmented } from "@/components/Choice/Choice";
import { Lesson } from "@/components/Lesson/Lesson";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { LiveRegion } from "@/components/Status/Status";
import { ApiError } from "@/platform/api/client";
import { useOptions, useStartSession, useTenseUnit, useToday, type Me, type PlanStep, type SessionKind, type Today, type WelcomeBack } from "@/platform/api/queries";
import { t, tPlural } from "@/platform/copy";
import { useRedirect } from "@/platform/effects";
import { dayLabel, dayPart } from "@/platform/format";
import { AppPage } from "@/features/session/AppPage";
import { PageError } from "@/features/session/SessionGate";
import { useSettingsSave, useStatus } from "@/features/settings/useSettingsSave";
import { tenseLines } from "@/features/study/SessionDoneView";
import { currentStep, knownSteps, reviewedCount, stepName, tensePlanStep, todayState } from "@/features/study/study";
import { setName } from "@/features/practice/sets";
import { stepName as stepLabel } from "@/features/tenses/tenses";
import styles from "./today.module.css";

const GREETING = {
  morning: "today.greeting.morning",
  afternoon: "today.greeting.afternoon",
  evening: "today.greeting.evening",
} as const;

export function TodayView() {
  return (
    <AppPage section="today" aside={<StudyDay />}>
      {(me) => <TodayContent me={me} />}
    </AppPage>
  );
}

function StudyDay() {
  const today = useToday();
  return today.data ? dayLabel(today.data.study_day) : null;
}

function startError(error: unknown): string {
  return error && !(error instanceof ApiError && error.status === 409) ? t("common.saveError") : "";
}

function TodayContent({ me }: { me: Me }) {
  const today = useToday();
  const start = useStartSession();
  useRedirect(start.isSuccess ? "/session/" : null, "push");
  const onboardingRequired = today.error instanceof ApiError && today.error.code === "onboarding_required";
  if (today.isError && !today.data && !onboardingRequired) return <PageError onRetry={() => void today.refetch()} />;
  if (!today.data) return <Skeleton label={t("common.loading")} shape="page" />;
  const state = todayState(today.data);
  return (
    <div className={styles.today}>
      <Header today={today.data} />
      {today.data.welcome && (state === "ready" || state === "active") && <WelcomeCard welcome={today.data.welcome} catchUp={today.data.catch_up !== null} />}
      {state === "ready" && <ReadySession me={me} today={today.data} starting={start.isPending} onStart={(kind) => start.mutate({ restart: false, kind })} />}
      {state === "active" && (
        <ResumeSession today={today.data} starting={start.isPending} onStartOver={() => start.mutate({ restart: true, kind: today.data.active?.kind ?? "full" })} />
      )}
      {state === "done" && <DoneSession today={today.data} />}
      {state === "empty" && <EmptySession />}
      <LiveRegion tone="error">{startError(start.error)}</LiveRegion>
    </div>
  );
}

function habitLine({ streak_days: streak, week_done: done, freezes }: Today["habit"]): string {
  const habit = streak > 0 ? t("today.habit.streak", { days: streak, done }) : t("today.habit.week", { done });
  if (freezes === null || freezes === undefined) return habit;
  return t("today.habit.withFreezes", { habit, freezes: tPlural("today.habit.freezes", freezes, { count: freezes }) });
}

function dayStyle(practised: boolean, frozen: boolean): string | undefined {
  if (practised) return styles.dayOn;
  return frozen ? styles.dayFrozen : styles.day;
}

function dayClass(practised: boolean, frozen: boolean, isToday: boolean): string {
  const base = dayStyle(practised, frozen) ?? "";
  return isToday ? `${base} ${styles.dayToday}` : base;
}

function stripLabel(practised: number, frozen: number): string {
  if (frozen === 0) return t("today.habit.strip", { days: practised });
  return tPlural("today.habit.stripFrozen", frozen, { days: practised, count: frozen });
}

function Header({ today }: { today: Today }) {
  const { strip } = today.habit;
  const frozen = today.habit.frozen ?? [];
  const frozenCount = frozen.filter(Boolean).length;
  return (
    <>
      <header className={styles.header}>
        <h1 className={styles.title}>{t(GREETING[dayPart()])}</h1>
        <p className={styles.habit}>
          <span className={styles.wideOnly}>{t("today.habit.date", { date: dayLabel(today.study_day) })}</span>
          {habitLine(today.habit)}
        </p>
      </header>
      <div className={styles.stripRow}>
        <div role="img" aria-label={stripLabel(strip.filter(Boolean).length, frozenCount)} className={styles.strip}>
          {strip.map((practised, index) => (
            <i key={index} className={dayClass(practised, frozen[index] === true, index === strip.length - 1)} />
          ))}
        </div>
        {frozenCount > 0 && (
          <p className={styles.frozenKey}>
            <i className={styles.dayFrozen} aria-hidden="true" />
            {tPlural("today.habit.frozenDays", frozenCount, { count: frozenCount })}
          </p>
        )}
      </div>
    </>
  );
}

function SessionLength({ me }: { me: Me }) {
  const options = useOptions();
  const { status, say } = useStatus();
  const save = useSettingsSave(say);
  const minutes = options.data?.session_minutes ?? [10, 20];
  return (
    <div className={styles.length}>
      <Segmented
        hideLegend
        legend={t("today.session.length")}
        choices={minutes.map((value) => ({ value: String(value), label: t("today.session.minutes", { minutes: value }) }))}
        value={String(me.settings.session_minutes)}
        onChange={(value) => save("session", { session_minutes: Number(value) })}
      />
      <LiveRegion tone="error">{status?.tone === "error" ? status.text : ""}</LiveRegion>
    </div>
  );
}

type ReadyProps = { me: Me; today: Today; starting: boolean; onStart: (kind: SessionKind) => void };

function ReadySession({ me, today, starting, onStart }: ReadyProps) {
  const steps = knownSteps(today);
  const tense = tensePlanStep(today);
  const catchUp = today.welcome && today.catch_up;
  return (
    <>
      <div className={styles.sessionArea}>
        <section aria-labelledby="session-title" className={styles.sessionCard}>
          <div className={styles.cardHead}>
            <h2 id="session-title" className={styles.cardTitle}>
              {t("today.session.title")}
            </h2>
            <span className={styles.summary}>{tPlural("today.session.summary", steps.length, { steps: steps.length, minutes: today.plan.minutes })}</span>
            <SessionLength me={me} />
          </div>
          <ol className={styles.steps}>
            {steps.map((step, index) => (
              <li key={step.kind} className={styles.step}>
                <span className={styles.stepNumber} aria-hidden="true">
                  {index + 1}
                </span>
                <PlanStepText step={step} />
                <span className={styles.stepMinutes}>{t("today.session.minutes", { minutes: step.minutes })}</span>
              </li>
            ))}
          </ol>
          {today.catch_up && (
            <p className={styles.muted}>
              {tPlural("today.catchUp.line", today.catch_up.days, { tonight: today.catch_up.tonight, days: today.catch_up.days })}
            </p>
          )}
        </section>
        <DockedAction aboveTabs>
          <Button block disabled={starting} onClick={() => onStart("full")}>
            {catchUp ? t("today.welcome.start") : t("today.session.start", { minutes: today.plan.minutes })}
          </Button>
        </DockedAction>
      </div>
      {today.quick && <QuickCard cards={today.quick.cards} starting={starting} onStart={() => onStart("quick")} />}
      {tense && <TonightPattern unitId={tense.unit_id} showGloss={me.settings.explanation_lang === "vi"} />}
    </>
  );
}

function WelcomeCard({ welcome, catchUp }: { welcome: WelcomeBack; catchUp: boolean }) {
  return (
    <section aria-labelledby="welcome-title" className={styles.card}>
      <h2 id="welcome-title" className={styles.cardTitle}>
        {t("today.welcome.title")}
      </h2>
      <p className={styles.secondary}>
        {welcome.kind === "freeze_kept" ? t("today.welcome.freezeKept", { days: welcome.streak_days }) : t("today.welcome.newStreak")}
      </p>
      {catchUp && <p className={styles.secondary}>{t("today.welcome.catchUp")}</p>}
    </section>
  );
}

function QuickCard({ cards, starting, onStart }: { cards: number; starting: boolean; onStart: () => void }) {
  return (
    <section aria-labelledby="quick-title" className={styles.card}>
      <h2 id="quick-title" className={styles.cardTitle}>
        {t("today.quick.title")}
      </h2>
      <p className={styles.secondary}>{tPlural("today.quick.body", cards, { count: cards })}</p>
      <span>
        <Button variant="secondary" size="medium" disabled={starting} onClick={onStart}>
          {t("today.quick.start")}
        </Button>
      </span>
    </section>
  );
}

function planStepText(step: PlanStep): [string, string] | null {
  if (step.kind === "tense") return [t("today.step.tense.title", { title: step.title }), t("today.step.tense.detail", { step: step.unit_step, name: stepLabel(step.step_key) })];
  if (step.kind === "warm_up") return [tPlural("today.step.warmUp.title", step.count, { count: step.count }), step.topics.join(" · ")];
  if (step.kind === "practice") return [tPlural("today.step.practice.title", step.questions, { count: step.questions }), setName(step)];
  return null;
}

function PlanStepText({ step }: { step: PlanStep }) {
  const text = planStepText(step);
  if (!text) return null;
  const [title, detail] = text;
  return (
    <span className={styles.stepText}>
      <span className={styles.stepTitle}>{title}</span>
      <span className={styles.stepDetail}>{detail}</span>
    </span>
  );
}

function TonightPattern({ unitId, showGloss }: { unitId: string; showGloss: boolean }) {
  const unit = useTenseUnit(unitId);
  if (unit.isError && !unit.data) return null;
  return (
    <section aria-labelledby="pattern-title" className={styles.pattern}>
      <h2 id="pattern-title" className={styles.patternTitle}>
        {t("today.pattern.title")}
      </h2>
      {unit.data ? (
        <Lesson lesson={unit.data.lesson} title={unit.data.title} showGloss={showGloss} compact />
      ) : (
        <Skeleton label={t("common.loading")} shape="card" />
      )}
    </section>
  );
}

function ResumeSession({ today, starting, onStartOver }: { today: Today; starting: boolean; onStartOver: () => void }) {
  const session = today.active;
  if (!session) return null;
  const step = currentStep(session);
  return (
    <section aria-labelledby="resume-title" className={styles.card}>
      <h2 id="resume-title" className={styles.cardTitle}>
        {t("today.resume.title")}
      </h2>
      <p className={styles.secondary}>
        {t("today.resume.detail", {
          step: step?.position ?? session.steps.length,
          total: session.steps.length,
          name: t(stepName(step?.kind ?? "")),
          minutes: session.minutes_left,
        })}
      </p>
      <div className={styles.actions}>
        <ButtonLink href="/session/" size="medium">
          {t("today.resume.continue")}
        </ButtonLink>
        <Button variant="secondary" size="medium" disabled={starting} onClick={onStartOver}>
          {t("today.resume.startOver")}
        </Button>
      </div>
      <p className={styles.muted}>{t("today.resume.saved")}</p>
    </section>
  );
}

function doneLine(today: Today): string {
  const reviewed = today.finished ? reviewedCount(today.finished) : 0;
  const tense = today.finished?.summary?.tense;
  const practice = today.finished?.summary?.practice;
  if (reviewed === 0 && tense) return tenseLines(tense)[0] ?? "";
  if (reviewed === 0 && practice) return t("today.sessionDone.practice", { right: practice.right, total: practice.total });
  return tPlural("today.done.line", reviewed, { reviewed });
}

function DoneSession({ today }: { today: Today }) {
  return (
    <section aria-labelledby="done-title" className={styles.card}>
      <h2 id="done-title" className={styles.cardTitle}>
        {t("today.done.title")}
      </h2>
      <p className={styles.secondary}>{doneLine(today)}</p>
      <Link href="/session/done/" className={styles.link}>
        {t("today.done.summary")}
      </Link>
    </section>
  );
}

function EmptySession() {
  return (
    <section aria-labelledby="empty-title" className={styles.card}>
      <h2 id="empty-title" className={styles.cardTitle}>
        {t("today.empty.title")}
      </h2>
      <p className={styles.secondary}>{t("today.empty.body")}</p>
    </section>
  );
}
