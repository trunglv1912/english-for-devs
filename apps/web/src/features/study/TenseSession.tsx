"use client";

import { Button } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { LiveRegion } from "@/components/Status/Status";
import { usePracticeRun, useTenseUnit, type StudySession, type TenseUnit } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { useFocusOnMount } from "@/platform/effects";
import { isConflict } from "@/features/practice/practice";
import { PageError } from "@/features/session/SessionGate";
import { SessionFrame } from "@/features/study/SessionFrame";
import { finishLabel, type TenseStudyStep } from "@/features/study/study";
import { practiseLabel, StepBody, UnitHeader } from "@/features/tenses/UnitView";
import { useUnitFlow, type UnitFlow } from "@/features/tenses/useUnitFlow";
import styles from "./study.module.css";

type TenseSessionProps = {
  session: StudySession;
  step: TenseStudyStep;
  showGloss: boolean;
  finishing: boolean;
  finishError: unknown;
  onFinish: () => void;
};

export function TenseSession(props: TenseSessionProps) {
  const unit = useTenseUnit(props.step.unit_id);
  if (!unit.data) {
    const empty = { label: t("tenses.unit.progress"), text: t("practice.card.count", { position: 0, total: 1 }), position: 0, total: 1 };
    return (
      <SessionFrame session={props.session} step={props.step} progress={empty} finishDisabled onFinish={props.onFinish}>
        {unit.isError ? <PageError onRetry={() => void unit.refetch()} /> : <Skeleton label={t("common.loading")} shape="card" />}
      </SessionFrame>
    );
  }
  return <UnitStep {...props} unit={unit.data} />;
}

function stepDone(unit: TenseUnit, step: TenseStudyStep, flow: UnitFlow): boolean {
  if (flow.run) return false;
  if (step.unit_step !== 3) return unit.steps[step.unit_step - 1]?.done ?? false;
  return flow.result !== null || (step.total > 0 && step.done >= step.total && !unit.practice.run);
}

function UnitStep({ session, step, unit, showGloss, finishing, finishError, onFinish }: TenseSessionProps & { unit: TenseUnit }) {
  const flow = useUnitFlow(unit);
  const run = usePracticeRun(flow.run).data;
  const headingRef = useFocusOnMount<HTMLHeadingElement>();
  const view = step.unit_step;
  const done = stepDone(unit, step, flow);
  const position = run ? Math.min(run.position, run.total) : Number(done);
  const total = run?.total ?? 1;
  const progress = { label: t("tenses.unit.progress"), text: t("practice.card.count", { position, total }), position, total };
  const finish = () => {
    if (done && !finishing) onFinish();
  };
  const finishNotice = finishError ? t(isConflict(finishError) ? "practice.feedback.stale" : "practice.feedback.saveError") : "";
  const act = view === 3 ? () => flow.practise(() => undefined) : () => flow.acknowledge(view, () => undefined);
  const label = view === 3 ? practiseLabel(unit) : t(view === 4 ? "tenses.unit.done" : "tenses.unit.continue");
  return (
    <SessionFrame session={session} step={step} progress={progress} finishDisabled={!done || finishing} onFinish={finish}>
      <section aria-labelledby="unit-title" className={styles.unit}>
        <UnitHeader unit={unit} view={view} headingRef={headingRef} />
        <LiveRegion tone={finishError ? "error" : flow.noticeTone}>{finishNotice || flow.notice}</LiveRegion>
        {done && !flow.result ? (
          <StepFinished />
        ) : (
          <StepBody unit={unit} view={view} flow={flow} showGloss={showGloss} aboveTabs={false} onRunFinish={flow.finish} />
        )}
        {!flow.run && (
          <DockedAction phoneOnly={done}>
            <Button block disabled={done ? finishing : flow.busy} onClick={done ? finish : act}>
              {done ? t(finishLabel(session, step)) : label}
            </Button>
          </DockedAction>
        )}
      </section>
    </SessionFrame>
  );
}

function StepFinished() {
  const ref = useFocusOnMount<HTMLHeadingElement>();
  return (
    <h2 ref={ref} tabIndex={-1} className={styles.doneTitle}>
      {t("tenses.unit.stepFinished")}
    </h2>
  );
}
