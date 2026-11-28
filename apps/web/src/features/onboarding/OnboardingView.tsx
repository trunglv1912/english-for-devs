"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState, type Ref } from "react";
import { Button } from "@/components/Button/Button";
import { RadioCards } from "@/components/Choice/Choice";
import { SelectField, TextField } from "@/components/Field/Field";
import { CenteredPage } from "@/components/Page/Page";
import { Loading, LiveRegion } from "@/components/Status/Status";
import { api, call, stepTag, type Schemas } from "@/platform/api/client";
import { queryKeys, useOptions, type Me, type Options } from "@/platform/api/queries";
import { t, tOr, type CopyKey } from "@/platform/copy";
import { useFocusOnChange } from "@/platform/effects";
import { keyedChoices, languageChoices, minuteChoices, reminderChoices, reminderValue, NO_REMINDER } from "@/features/session/options";
import { PageError, SessionGate } from "@/features/session/SessionGate";
import styles from "./onboarding.module.css";

type StepBody = Schemas["AboutYouStep"] | Schemas["GoalStep"] | Schemas["SessionStep"];
type Step = 1 | 2 | 3 | 4;
type Answers = { explanation_lang: string; role: string; role_other: string; goal: string; minutes: string; reminder: string };

const STEP_TITLES: Record<1 | 2 | 3, CopyKey> = {
  1: "onboarding.step1.title",
  2: "onboarding.step2.title",
  3: "onboarding.step3.title",
};

function answersFrom(settings: Me["settings"] | Options["defaults"]): Answers {
  return {
    explanation_lang: settings.explanation_lang,
    role: settings.role,
    role_other: "role_other" in settings ? (settings.role_other ?? "") : "",
    goal: settings.goal,
    minutes: String(settings.session_minutes),
    reminder: settings.reminder_time ?? NO_REMINDER,
  };
}

function stepBody(step: 1 | 2 | 3, answers: Answers, skip: boolean): StepBody {
  if (step === 1) {
    const roleOther = answers.role === "other" && answers.role_other.trim() ? answers.role_other.trim() : null;
    const data = { explanation_lang: answers.explanation_lang, role: answers.role, role_other: roleOther };
    return skip ? { step: stepTag(1), skip } : { step: stepTag(1), skip, data };
  }
  if (step === 2) return skip ? { step: stepTag(2), skip } : { step: stepTag(2), skip, data: { goal: answers.goal } };
  const data = { session_minutes: Number(answers.minutes), reminder_time: reminderValue(answers.reminder) };
  return skip ? { step: stepTag(3), skip } : { step: stepTag(3), skip, data };
}

function lastSegment(key: string | undefined): string {
  return key?.split(".").pop() ?? "";
}

export function readySummary(options: Options, answers: Answers): string {
  const role = lastSegment(options.roles.find((option) => option.id === answers.role)?.label_key);
  const goal = lastSegment(options.goals.find((option) => option.id === answers.goal)?.label_key);
  return t("onboarding.ready.summary", {
    minutes: answers.minutes,
    role: tOr(`onboarding.ready.role.${role}`, t("onboarding.ready.role.other")),
    goal: tOr(`onboarding.ready.goal.${goal}`, ""),
  });
}

export function OnboardingView() {
  return <SessionGate page="onboarding">{(me) => <OnboardingLoader me={me} />}</SessionGate>;
}

function OnboardingLoader({ me }: { me: Me }) {
  const options = useOptions();
  if (options.isError) {
    return (
      <CenteredPage width="wide">
        <PageError onRetry={() => void options.refetch()} />
      </CenteredPage>
    );
  }
  if (!options.data) {
    return (
      <CenteredPage width="wide">
        <Loading label={t("common.loading")} />
      </CenteredPage>
    );
  }
  return <OnboardingFlow me={me} options={options.data} />;
}

function clampStep(step: number): 1 | 2 | 3 {
  return step <= 1 ? 1 : step >= 3 ? 3 : 2;
}

export function OnboardingFlow({ me, options }: { me: Me; options: Options }) {
  const savedStep = clampStep(me.onboarding.step);
  const [step, setStep] = useState<Step>(savedStep);
  const [resuming, setResuming] = useState(savedStep > 1);
  const [answers, setAnswers] = useState<Answers>(() => answersFrom(me.settings));
  const headingRef = useFocusOnChange<HTMLHeadingElement>(`${step}-${resuming}`);
  const router = useRouter();
  const queryClient = useQueryClient();
  const save = useMutation({ mutationFn: (body: StepBody) => call(api.PATCH("/api/me/onboarding", { body })) });

  const set = (patch: Partial<Answers>) => setAnswers((current) => ({ ...current, ...patch }));

  const advance = (skip: boolean) => {
    if (step === 4) return;
    save.mutate(stepBody(step, answers, skip), {
      onSuccess: () => {
        if (skip) {
          const defaults = answersFrom(options.defaults);
          if (step === 1) set({ explanation_lang: defaults.explanation_lang, role: defaults.role, role_other: "" });
          if (step === 2) set({ goal: defaults.goal });
          if (step === 3) set({ minutes: defaults.minutes, reminder: defaults.reminder });
        }
        setStep((step + 1) as Step);
      },
    });
  };

  const start = () => {
    queryClient.removeQueries({ queryKey: queryKeys.me });
    router.push("/today/");
  };

  const stepLabel = step === 4 ? t("onboarding.allSet") : t("onboarding.stepLabel", { step });
  const progress = <Progress step={resuming ? savedStep : step} />;

  if (resuming) {
    return (
      <CenteredPage width="wide" aside={<span className={styles.stepLabel}>{stepLabel}</span>}>
        <section className={styles.card} aria-labelledby="resume-title">
          <h1 id="resume-title" ref={headingRef} tabIndex={-1} className={styles.title}>
            {t("onboarding.resume.title")}
          </h1>
          <p className={styles.secondary}>{t("onboarding.resume.body", { step: savedStep, title: t(STEP_TITLES[savedStep]) })}</p>
          {progress}
          <span>
            <Button onClick={() => setResuming(false)}>{t("common.continue")}</Button>
          </span>
        </section>
      </CenteredPage>
    );
  }

  return (
    <CenteredPage width="wide" aside={<span className={styles.stepLabel}>{stepLabel}</span>}>
      {progress}
      <section className={styles.card} aria-labelledby="step-title">
        {step === 1 && (
          <>
            <StepHeading headingRef={headingRef} title="onboarding.step1.title" subtitle="onboarding.step1.subtitle" />
            <div className={styles.narrowField}>
              <SelectField
                label={t("onboarding.language.label")}
                hint={t("onboarding.language.hint")}
                options={languageChoices(options)}
                value={answers.explanation_lang}
                onChange={(event) => set({ explanation_lang: event.target.value })}
              />
            </div>
            <RadioCards
              legend={t("onboarding.role.legend")}
              columns="auto"
              choices={keyedChoices(options.roles)}
              value={answers.role}
              onChange={(role) => set({ role })}
            />
            {answers.role === "other" && (
              <TextField
                label={t("onboarding.roleOther.label")}
                maxLength={80}
                value={answers.role_other}
                onChange={(event) => set({ role_other: event.target.value })}
              />
            )}
            <p className={styles.note}>
              <strong>{t("onboarding.industry.title")}</strong>
              <span className={styles.secondary}>{t("onboarding.industry.more")}</span>
            </p>
          </>
        )}
        {step === 2 && (
          <>
            <StepHeading headingRef={headingRef} title="onboarding.step2.title" subtitle="onboarding.step2.subtitle" />
            <RadioCards
              legend={t("onboarding.goal.legend")}
              hideLegend
              choices={keyedChoices(options.goals)}
              value={answers.goal}
              onChange={(goal) => set({ goal })}
            />
          </>
        )}
        {step === 3 && (
          <>
            <StepHeading headingRef={headingRef} title="onboarding.step3.title" subtitle="onboarding.step3.subtitle" />
            <RadioCards
              legend={t("onboarding.length.legend")}
              columns="two"
              choices={minuteChoices(options, true)}
              value={answers.minutes}
              onChange={(minutes) => set({ minutes })}
            />
            <div className={styles.narrowField}>
              <SelectField
                label={t("onboarding.reminder.label")}
                options={reminderChoices(options)}
                value={answers.reminder}
                onChange={(event) => set({ reminder: event.target.value })}
              />
            </div>
          </>
        )}
        {step === 4 && (
          <>
            <div className={styles.heading} role="status">
              <h1 id="step-title" ref={headingRef} tabIndex={-1} className={styles.title}>
                {t("onboarding.ready.title")}
              </h1>
              <p className={styles.secondary}>{readySummary(options, answers)}</p>
            </div>
            <ReadyList />
            <span>
              <Button variant="link" size="medium" onClick={() => setStep(1)}>
                {t("onboarding.ready.changeAnswers")}
              </Button>
            </span>
          </>
        )}
        <LiveRegion tone="error">{save.isError ? t("common.saveError") : ""}</LiveRegion>
      </section>
      <div className={styles.footer}>
        <span className={step === 1 ? styles.hidden : undefined}>
          <Button variant="tertiary" disabled={save.isPending} onClick={() => setStep((step - 1) as Step)}>
            {t("common.back")}
          </Button>
        </span>
        {step === 4 ? (
          <Button onClick={start}>{t("onboarding.ready.start")}</Button>
        ) : (
          <span className={styles.next}>
            <Button variant="tertiary" disabled={save.isPending} onClick={() => advance(true)}>
              {t("common.skip")}
            </Button>
            <Button disabled={save.isPending} onClick={() => advance(false)}>
              {t("common.continue")}
            </Button>
          </span>
        )}
      </div>
    </CenteredPage>
  );
}

function StepHeading({ headingRef, title, subtitle }: { headingRef: Ref<HTMLHeadingElement>; title: CopyKey; subtitle: CopyKey }) {
  return (
    <div className={styles.heading}>
      <h1 id="step-title" ref={headingRef} tabIndex={-1} className={styles.title}>
        {t(title)}
      </h1>
      <p className={styles.secondary}>{t(subtitle)}</p>
    </div>
  );
}

function Progress({ step }: { step: number }) {
  return (
    <div className={styles.progress} aria-hidden="true">
      {[1, 2, 3].map((bar) => (
        <span key={bar} className={bar <= step ? styles.barDone : styles.bar} />
      ))}
    </div>
  );
}

export function ReadyList() {
  const items: [CopyKey, CopyKey][] = [
    ["onboarding.ready.item1.title", "onboarding.ready.item1.detail"],
    ["onboarding.ready.item2.title", "onboarding.ready.item2.detail"],
    ["onboarding.ready.item3.title", "onboarding.ready.item3.detail"],
  ];
  return (
    <ol className={styles.ready}>
      {items.map(([title, detail], index) => (
        <li key={title} className={styles.readyItem}>
          <span className={styles.readyNumber} aria-hidden="true">
            {index + 1}
          </span>
          <span>
            <span className={styles.readyTitle}>{t(title)}</span>
            <span className={styles.readyDetail}>{t(detail)}</span>
          </span>
        </li>
      ))}
    </ol>
  );
}
