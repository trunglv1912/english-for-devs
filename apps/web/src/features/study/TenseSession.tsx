"use client";

import { useState } from "react";
import { Button } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { LiveRegion } from "@/components/Status/Status";
import { usePracticeRun, useTenseUnit, type StudySession, type TenseUnit } from "@/platform/api/queries";
import { isGone, PRACTICE_NOTICE, saveNotice } from "@/platform/api/retry";
import { t } from "@/platform/copy";
import { useFocusOnMount } from "@/platform/effects";
import { PageError } from "@/features/session/SessionGate";
import { SessionFrame } from "@/features/study/SessionFrame";
import { finishLabel, type TenseStudyStep } from "@/features/study/study";
import { unlockLine } from "@/features/tenses/tenses";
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
  onAct: () => void;
};

function progressOf(position: number, total: number) {
  return { label: t("tenses.unit.progress"), text: t("practice.card.count", { position, total }), position, total };
}

export function TenseSession(props: TenseSessionProps) {
  const unit = useTenseUnit(props.step.unit_id);
  if (unit.data) return <UnitStep {...props} unit={unit.data} />;
  if (isGone(unit.error)) return <RetiredStep {...props} />;
  return (
    <SessionFrame session={props.session} step={props.step} progress={progressOf(0, 1)} finishDisabled onFinish={props.onFinish}>
      {unit.isError ? <PageError onRetry={() => void unit.refetch()} /> : <Skeleton label={t("common.loading")} shape="card" />}
    </SessionFrame>
  );
}

function RetiredStep({ session, step, finishing, finishError, onFinish }: TenseSessionProps) {
  const notice = saveNotice(finishError, PRACTICE_NOTICE);
  const finish = () => {
    if (!finishing) onFinish();
  };
  return (
    <SessionFrame session={session} step={step} progress={progressOf(1, 1)} finishDisabled={finishing} onFinish={finish}>
      <LiveRegion tone={notice.tone}>{notice.text}</LiveRegion>
      <StepFinished />
      <DockedAction phoneOnly>
        <Button block disabled={finishing} onClick={finish}>
          {t(finishLabel(session, step))}
        </Button>
      </DockedAction>
    </SessionFrame>
  );
}

function stepDone(unit: TenseUnit, step: TenseStudyStep, flow: UnitFlow): boolean {
  if (flow.run) return false;
  if (step.unit_step !== 3) return unit.steps[step.unit_step - 1]?.done ?? false;
  if (unit.practice.count === 0) return true;
  return flow.result !== null || (step.total > 0 && step.done >= step.total && !unit.practice.run);
}

function UnitStep({ session, step, unit, showGloss, finishing, finishError, onFinish, onAct }: TenseSessionProps & { unit: TenseUnit }) {
  const flow = useUnitFlow(unit);
  const run = usePracticeRun(flow.run).data;
  const [shownAt, setShownAt] = useState<number | null>(null);
  const headingRef = useFocusOnMount<HTMLHeadingElement>();
  const view = step.unit_step;
  const done = stepDone(unit, step, flow);
  const position = run ? (shownAt ?? Math.min(run.position, run.total)) : Number(done);
  const progress = progressOf(position, run?.total ?? 1);
  const finish = () => {
    if (done && !finishing) onFinish();
  };
  const notice = finishError ? saveNotice(finishError, PRACTICE_NOTICE) : flow.notice;
  const act = () => {
    onAct();
    setShownAt(null);
    if (view === 3) flow.practise(() => undefined);
    else flow.acknowledge(view, () => undefined);
  };
  const label = view === 3 ? practiseLabel(unit) : t(view === 4 ? "tenses.unit.done" : "tenses.unit.continue");
  const waiting = view === 3 && !done && !flow.run && !flow.result;
  return (
    <SessionFrame session={session} step={step} progress={progress} finishDisabled={!done || finishing} onFinish={finish}>
      <section aria-labelledby="unit-title" className={styles.unit}>
        <UnitHeader unit={unit} view={view} headingRef={headingRef} />
        <LiveRegion tone={notice.tone}>{notice.text}</LiveRegion>
        {done && !flow.result ? (
          <StepFinished />
        ) : (
          <StepBody unit={unit} view={view} flow={flow} showGloss={showGloss} aboveTabs={false} lastLabel="practice.card.seeResult" onShown={setShownAt} />
        )}
        {waiting && <p className={styles.guidance}>{unlockLine(unit)}</p>}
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
