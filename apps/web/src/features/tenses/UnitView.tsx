"use client";

import { useId, type ReactNode, type Ref } from "react";
import { Lesson, Mistake } from "@/components/Lesson/Lesson";
import { StepBar } from "@/components/StepBar/StepBar";
import type { PracticeRun, TenseUnit } from "@/platform/api/queries";
import { t, tPlural, type CopyKey } from "@/platform/copy";
import { useFocusOnMount } from "@/platform/effects";
import { RunView } from "@/features/practice/RunView";
import { kicker, needsAnotherWay, stepBar, workedExamples, type View } from "@/features/tenses/tenses";
import type { UnitFlow } from "@/features/tenses/useUnitFlow";
import styles from "./tenses.module.css";

type HeaderProps = { unit: TenseUnit; view: View; headingRef?: Ref<HTMLHeadingElement>; onSelect?: (n: number) => void };

export function UnitHeader({ unit, view, headingRef, onSelect }: HeaderProps) {
  return (
    <>
      <header className={styles.unitHeader}>
        <p className={styles.kicker}>{kicker(unit, view)}</p>
        <h1 id="unit-title" ref={headingRef} tabIndex={-1} className={styles.title}>
          {unit.title}
        </h1>
        <p className={styles.goal}>{unit.goal}</p>
      </header>
      <StepBar
        label={t("tenses.unit.steps")}
        doneLabel={t("tenses.unit.stepDone")}
        steps={stepBar(unit)}
        current={view === "done" ? null : view}
        onSelect={onSelect}
      />
    </>
  );
}

type BodyProps = {
  unit: TenseUnit;
  view: View;
  flow: UnitFlow;
  showGloss: boolean;
  aboveTabs: boolean;
  lastLabel?: CopyKey;
  onShown?: (position: number | null) => void;
};

export function StepBody({ unit, view, flow, showGloss, aboveTabs, lastLabel, onShown }: BodyProps) {
  if (view === 1 || view === "done") return <Lesson lesson={unit.lesson} title={unit.title} showGloss={showGloss} />;
  if (view === 2) return <Examples unit={unit} />;
  if (view === 4) return <UseIt unit={unit} />;
  if (flow.run) return <RunView key={flow.run.id} run={flow.run} aboveTabs={aboveTabs} lastLabel={lastLabel} onFinish={flow.finish} onShown={onShown} />;
  if (flow.result) return <RunResult unit={unit} run={flow.result} />;
  return needsAnotherWay(unit) ? <AnotherWay unit={unit} /> : null;
}

export function practiseLabel(unit: TenseUnit): string {
  return unit.practice.fails > 0 && !unit.practice.passed
    ? t("tenses.result.again")
    : tPlural("tenses.unit.practise", unit.practice.count, { count: unit.practice.count });
}

function Panel({ title, children }: { title: string; children: ReactNode }) {
  const id = useId();
  return (
    <section aria-labelledby={id} className={styles.panel}>
      <h2 id={id} className={styles.panelTitle}>
        {title}
      </h2>
      {children}
    </section>
  );
}

function Examples({ unit }: { unit: TenseUnit }) {
  return (
    <>
      <Panel title={t("tenses.unit.examples")}>
        <ul className={styles.list}>
          {unit.lesson.examples.map((example) => (
            <li key={example} className={styles.example}>
              {example}
            </li>
          ))}
        </ul>
      </Panel>
      <Panel title={t("tenses.unit.mistakes")}>
        <ul className={styles.list}>
          {unit.lesson.mistakes.map((mistake) => (
            <li key={mistake.wrong} className={styles.mistake}>
              <Mistake mistake={mistake} />
            </li>
          ))}
        </ul>
      </Panel>
    </>
  );
}

function UseIt({ unit }: { unit: TenseUnit }) {
  return (
    <Panel title={t("tenses.use.title")}>
      <p className={styles.usePrompt}>{unit.use.prompt}</p>
      <p className={styles.muted}>{t("tenses.use.hint")}</p>
    </Panel>
  );
}

function RunResult({ unit, run }: { unit: TenseUnit; run: PracticeRun }) {
  const ref = useFocusOnMount<HTMLHeadingElement>();
  const passed = run.status === "passed";
  const passedLine = unit.unlock.next ? t("tenses.result.passed", { number: unit.number + 1 }) : t("tenses.result.passedLast");
  return (
    <>
      <section aria-labelledby="run-result" className={styles.result}>
        <h2 id="run-result" ref={ref} tabIndex={-1} className={styles.score}>
          {t("tenses.result.score", { right: run.right, total: run.total })}
        </h2>
        <p className={styles.resultLine}>{passed ? passedLine : t(unit.practice.passed ? "tenses.result.failedKept" : "tenses.result.failed")}</p>
      </section>
      {!passed && needsAnotherWay(unit) && <AnotherWay unit={unit} />}
    </>
  );
}

function AnotherWay({ unit }: { unit: TenseUnit }) {
  return (
    <Panel title={t("tenses.result.another")}>
      <p className={styles.rule}>
        <span className={styles.ruleLabel}>{t("tenses.lesson.rule")}</span>
        {unit.lesson.rule_en}
      </p>
      <ul className={styles.list}>
        {workedExamples(unit).map((example) => (
          <li key={example} className={styles.example}>
            {example}
          </li>
        ))}
      </ul>
    </Panel>
  );
}
