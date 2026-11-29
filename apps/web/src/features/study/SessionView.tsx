"use client";

import { useState } from "react";
import { Button, ButtonLink } from "@/components/Button/Button";
import { Dialog } from "@/components/Dialog/Dialog";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { SessionBar } from "@/components/SessionBar/SessionBar";
import { SessionHeader } from "@/components/SessionHeader/SessionHeader";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { LiveRegion } from "@/components/Status/Status";
import { ApiError } from "@/platform/api/client";
import { useCompleteStep, useReview, useToday, useWarmUp, type Rating, type StudySession } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { useDialog } from "@/platform/dialog";
import { useFocusOnChange, useRedirect } from "@/platform/effects";
import { ReviewCard } from "@/features/phrases/ReviewCard";
import { PageError, SessionGate } from "@/features/session/SessionGate";
import { currentStep, sessionTarget } from "@/features/study/study";
import styles from "./study.module.css";

export function SessionView() {
  return <SessionGate page="app">{() => <SessionContent />}</SessionGate>;
}

function SessionContent() {
  const today = useToday();
  const complete = useCompleteStep();
  const target = complete.isPending ? null : sessionTarget(today.data, complete.isSuccess);
  useRedirect(target);
  const session = today.data?.active;
  const retryToday = () => void today.refetch();
  if (today.isError && !today.data) return <SessionError onRetry={retryToday} />;
  if (target || !session) return <SessionLoading />;
  return (
    <WarmUpSession
      session={session}
      todayFailed={today.isError}
      onRetryToday={retryToday}
      finishing={complete.isPending}
      finishError={complete.error}
      onFinish={(position) => complete.mutate({ sessionId: session.id, position })}
      onRate={complete.reset}
    />
  );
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

type Attempt = { card: string; id: string };
type WarmUpSessionProps = {
  session: StudySession;
  todayFailed: boolean;
  onRetryToday: () => void;
  finishing: boolean;
  finishError: unknown;
  onFinish: (position: number) => void;
  onRate: () => void;
};

const isConflict = (error: unknown) => error instanceof ApiError && error.status === 409;
const mayHaveSaved = (error: unknown) => error instanceof ApiError && (error.status === 0 || error.status >= 500);

function WarmUpSession({ session, todayFailed, onRetryToday, finishing, finishError, onFinish, onRate }: WarmUpSessionProps) {
  const warmUp = useWarmUp(session.id);
  const review = useReview(session.id);
  const leave = useDialog();
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const card = warmUp.data?.cards[0];
  const cardKey = card ? `${card.id}:${card.returns}` : "done";
  const focusRef = useFocusOnChange<HTMLParagraphElement & HTMLHeadingElement>(warmUp.data ? cardKey : null);
  const step = currentStep(session);
  const total = warmUp.data?.total ?? step?.total ?? 0;
  const done = warmUp.data?.done ?? step?.done ?? 0;
  const position = Math.min(done + 1, total);
  const progress = { label: t("phrases.review.progress"), text: t("phrases.review.count", { position, total }), position, total };
  const finished = warmUp.data !== undefined && !card;
  const error = finishError ?? review.error;
  const notice = error ? t(isConflict(error) ? "phrases.review.stale" : "phrases.review.saveError") : "";
  const waitingForToday = isConflict(warmUp.error);

  const rate = (rating: Rating) => {
    if (!card || review.isPending) return;
    const pending = mayHaveSaved(review.error) && attempt?.card === cardKey;
    const id = pending ? attempt.id : crypto.randomUUID();
    setAttempt({ card: cardKey, id });
    onRate();
    review.mutate({ id, card_id: card.id, rating });
  };
  const finish = () => {
    if (finished && !finishing) onFinish(step?.position ?? session.current ?? 1);
  };

  return (
    <main className={styles.session}>
      <div className={styles.phoneOnly}>
        <SessionHeader
          leaveLabel={t("today.bar.leave")}
          progressLabel={t("phrases.review.progress")}
          countText={progress.text}
          position={position}
          total={total}
          onLeave={leave.open}
        />
      </div>
      <div className={styles.body}>
        <div className={styles.wideOnly}>
          <SessionBar
            label={t("today.bar.label")}
            stepText={t("today.bar.step", { step: step?.position ?? 1, total: session.steps.length })}
            steps={session.steps.length}
            current={step?.position ?? 1}
            exitLabel={t("today.bar.exit")}
            finishLabel={t("today.bar.finish")}
            finishDisabled={!finished || finishing}
            onExit={leave.open}
            onFinish={finish}
          />
        </div>
        <LiveRegion tone={isConflict(error) ? "neutral" : "error"}>{notice}</LiveRegion>
        {warmUp.isError && !warmUp.data && !waitingForToday && <PageError onRetry={() => void warmUp.refetch()} />}
        {waitingForToday && todayFailed && <PageError onRetry={onRetryToday} />}
        {!warmUp.data && (!warmUp.isError || (waitingForToday && !todayFailed)) && <Skeleton label={t("common.loading")} shape="card" />}
        {card && <ReviewCard key={cardKey} card={card} progress={progress} promptRef={focusRef} saving={review.isPending} onRate={rate} />}
        {finished && (
          <section aria-labelledby="warm-up-done" className={styles.done}>
            <h2 id="warm-up-done" ref={focusRef} tabIndex={-1} className={styles.doneTitle}>
              {t("phrases.review.done")}
            </h2>
            <DockedAction phoneOnly>
              <Button block disabled={finishing} onClick={finish}>
                {t("today.bar.finish")}
              </Button>
            </DockedAction>
          </section>
        )}
      </div>
      <Dialog
        dialogRef={leave.ref}
        title={t("today.leave.title")}
        body={t("today.leave.body")}
        sheet
        actions={
          <>
            <Button onClick={leave.close}>{t("today.leave.keep")}</Button>
            <ButtonLink href="/today/" variant="secondary">
              {t("today.leave.leave")}
            </ButtonLink>
          </>
        }
      />
    </main>
  );
}
