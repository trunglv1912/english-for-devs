"use client";

import { useState } from "react";
import { Button } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { LiveRegion } from "@/components/Status/Status";
import { ApiError } from "@/platform/api/client";
import { usePracticeRun, useStartSessionPractice, type PracticeRun, type StudySession } from "@/platform/api/queries";
import { isConflict, PRACTICE_NOTICE, saveNotice } from "@/platform/api/retry";
import { t, tPlural } from "@/platform/copy";
import { useFocusOnMount, useStartOnce } from "@/platform/effects";
import { RunView } from "@/features/practice/RunView";
import { cameBackIn, setName } from "@/features/practice/sets";
import { PageError } from "@/features/session/SessionGate";
import { SessionFrame } from "@/features/study/SessionFrame";
import { finishLabel, type PracticeStudyStep } from "@/features/study/study";
import styles from "./study.module.css";

type PracticeSessionProps = {
  session: StudySession;
  step: PracticeStudyStep;
  finishing: boolean;
  finishError: unknown;
  onFinish: () => void;
};

type Finished = { run: PracticeRun; cameBack: number };

function nothingLeft(step: PracticeStudyStep, error: unknown): boolean {
  return !step.available || (error instanceof ApiError && error.code === "nothing_to_practise");
}

export function PracticeSession({ session, step, finishing, finishError, onFinish }: PracticeSessionProps) {
  const start = useStartSessionPractice(session.id);
  useStartOnce(start.mutate, step.available);
  const run = usePracticeRun(start.data ?? null).data;
  const [finished, setFinished] = useState<Finished | null>(null);
  const [shownAt, setShownAt] = useState<number | null>(null);
  const nothing = nothingLeft(step, start.error);
  const resumedDone = start.data && start.data.status !== "active" ? { run: start.data, cameBack: cameBackIn(start.data) } : null;
  const result = finished ?? resumedDone;
  const done = nothing || result !== null || step.status === "done";
  const total = nothing ? 1 : (run?.total ?? step.total);
  const position = run ? (shownAt ?? Math.min(run.position, run.total)) : Number(done);
  const moved = isConflict(start.error) && !nothing;
  const progress = { label: t("practice.title"), text: t("practice.card.count", { position, total: Math.max(total, 1) }), position, total: Math.max(total, 1) };
  const notice = saveNotice(finishError, PRACTICE_NOTICE);
  const finish = () => {
    if (done && !finishing) onFinish();
  };
  const finishButton = (
    <DockedAction phoneOnly>
      <Button block disabled={finishing} onClick={finish}>
        {t(finishLabel(session, step))}
      </Button>
    </DockedAction>
  );
  return (
    <SessionFrame session={session} step={step} progress={progress} finishDisabled={!done || finishing} onFinish={finish}>
      <LiveRegion tone={notice.tone}>{notice.text}</LiveRegion>
      {nothing && (
        <section className={styles.done}>
          <Heading text={t("practice.session.none")} />
          {finishButton}
        </section>
      )}
      {!nothing && result && (
        <section className={styles.done}>
          <Heading text={t("practice.result.title")} />
          <p className={styles.practiceScore}>{t("practice.result.score", { right: result.run.right, total: result.run.total })}</p>
          {result.cameBack > 0 && <p className={styles.guidance}>{tPlural("practice.result.returned", result.cameBack, { count: result.cameBack })}</p>}
          {finishButton}
        </section>
      )}
      {!nothing && !result && start.isError && !moved && <PageError onRetry={() => start.mutate()} />}
      {!nothing && !result && (moved || (!start.isError && !start.data)) && <Skeleton label={t("common.loading")} shape="card" />}
      {!nothing && !result && start.data && (
        <RunView
          key={start.data.id}
          run={start.data}
          aboveTabs={false}
          title={setName(step)}
          lastLabel="practice.card.seeResult"
          onShown={setShownAt}
          onFinish={(ended, cameBack) => setFinished({ run: ended, cameBack })}
        />
      )}
    </SessionFrame>
  );
}

function Heading({ text }: { text: string }) {
  const ref = useFocusOnMount<HTMLHeadingElement>();
  return (
    <h2 ref={ref} tabIndex={-1} className={styles.doneTitle}>
      {text}
    </h2>
  );
}
