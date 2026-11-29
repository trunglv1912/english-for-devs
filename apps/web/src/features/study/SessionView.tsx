"use client";

import { useState } from "react";
import { Button } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { LiveRegion } from "@/components/Status/Status";
import { useCompleteStep, useMe, useReview, useToday, useWarmUp, type Rating, type StudySession, type StudyStep } from "@/platform/api/queries";
import { attemptFor, isConflict, REVIEW_NOTICE, saveNotice, type Attempt } from "@/platform/api/retry";
import { t } from "@/platform/copy";
import { useFocusOnChange, useRedirect } from "@/platform/effects";
import { LeechNotice } from "@/features/phrases/LeechNotice";
import { ReviewCard } from "@/features/phrases/ReviewCard";
import { PageError, SessionGate } from "@/features/session/SessionGate";
import { currentStep, finishLabel, sessionTarget, type TenseStudyStep } from "@/features/study/study";
import { SessionFrame } from "@/features/study/SessionFrame";
import { PracticeSession } from "@/features/study/PracticeSession";
import { TenseSession } from "@/features/study/TenseSession";
import styles from "./study.module.css";

export function SessionView() {
  return <SessionGate page="app">{() => <SessionContent />}</SessionGate>;
}

function SessionContent() {
  const today = useToday();
  const complete = useCompleteStep();
  const target = complete.isPending ? null : sessionTarget(today.data, complete.data?.status === "finished");
  useRedirect(target);
  const session = today.data?.active;
  const step = session && currentStep(session);
  const retryToday = () => void today.refetch();
  if (today.isError && !today.data) return <SessionError onRetry={retryToday} />;
  if (target || !session || !step) return <SessionLoading />;
  const finish = {
    finishing: complete.isPending,
    finishError: complete.error,
    onFinish: () => complete.mutate({ sessionId: session.id, position: step.position }),
  };
  if (step.kind === "tense") return <TenseStep key={step.position} session={session} step={step} onAct={complete.reset} {...finish} />;
  if (step.kind === "practice") return <PracticeSession key={step.position} session={session} step={step} {...finish} />;
  return <WarmUpSession key={step.position} session={session} step={step} todayFailed={today.isError} onRetryToday={retryToday} onRate={complete.reset} {...finish} />;
}

function SessionLoading() {
  return (
    <main className={styles.session}>
      <div className={styles.body}>
        <Skeleton label={t("common.loading")} shape="card" />
      </div>
    </main>
  );
}

function SessionError({ onRetry }: { onRetry: () => void }) {
  return (
    <main className={styles.session}>
      <div className={styles.body}>
        <PageError onRetry={onRetry} />
      </div>
    </main>
  );
}

type FinishProps = { finishing: boolean; finishError: unknown; onFinish: () => void };

function TenseStep({ session, step, finishing, finishError, onFinish, onAct }: FinishProps & { session: StudySession; step: TenseStudyStep; onAct: () => void }) {
  const me = useMe();
  return (
    <TenseSession
      session={session}
      step={step}
      showGloss={me.data?.settings.explanation_lang === "vi"}
      finishing={finishing}
      finishError={finishError}
      onFinish={onFinish}
      onAct={onAct}
    />
  );
}

type WarmUpSessionProps = FinishProps & {
  session: StudySession;
  step: StudyStep;
  todayFailed: boolean;
  onRetryToday: () => void;
  onRate: () => void;
};

function WarmUpSession({ session, step, todayFailed, onRetryToday, finishing, finishError, onFinish, onRate }: WarmUpSessionProps) {
  const warmUp = useWarmUp(session.id);
  const review = useReview(session.id);
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const card = warmUp.data?.cards[0];
  const cardKey = card ? `${card.id}:${card.returns}` : "done";
  const paused = review.data?.paused ?? null;
  const shown = paused ? `paused:${paused.card_id}` : cardKey;
  const focusRef = useFocusOnChange<HTMLParagraphElement & HTMLHeadingElement>(warmUp.data ? shown : null);
  const total = warmUp.data?.total ?? step.total;
  const done = warmUp.data?.done ?? step.done;
  const position = Math.min(done + 1, total);
  const progress = { label: t("phrases.review.progress"), text: t("phrases.review.count", { position, total }), position, total };
  const finished = warmUp.data !== undefined && !card;
  const error = finishError ?? review.error;
  const notice = saveNotice(error, REVIEW_NOTICE);
  const waitingForToday = isConflict(warmUp.error);

  const rate = (rating: Rating) => {
    if (!card || review.isPending) return;
    const next = attemptFor(attempt, cardKey, review.error);
    setAttempt(next);
    onRate();
    review.mutate({ id: next.id, card_id: card.id, rating });
  };
  const finish = () => {
    if (finished && !finishing) onFinish();
  };

  return (
    <SessionFrame session={session} step={step} progress={progress} finishDisabled={!finished || finishing} onFinish={finish}>
      {(leaveTo) => (
        <>
          <LiveRegion tone={notice.tone}>{notice.text}</LiveRegion>
          {warmUp.isError && !warmUp.data && !waitingForToday && <PageError onRetry={() => void warmUp.refetch()} />}
          {waitingForToday && todayFailed && <PageError onRetry={onRetryToday} />}
          {!warmUp.data && (!warmUp.isError || (waitingForToday && !todayFailed)) && <Skeleton label={t("common.loading")} shape="card" />}
          {paused && <LeechNotice paused={paused} headingRef={focusRef} onContinue={review.reset} onLibrary={leaveTo} />}
          {!paused && card && <ReviewCard key={cardKey} card={card} place={{ kind: "session", progress }} promptRef={focusRef} saving={review.isPending} onRate={rate} />}
          {!paused && finished && (
            <section aria-labelledby="warm-up-done" className={styles.done}>
              <h2 id="warm-up-done" ref={focusRef} tabIndex={-1} className={styles.doneTitle}>
                {t("phrases.review.done")}
              </h2>
              <DockedAction phoneOnly>
                <Button block disabled={finishing} onClick={finish}>
                  {t(finishLabel(session, step))}
                </Button>
              </DockedAction>
            </section>
          )}
        </>
      )}
    </SessionFrame>
  );
}
