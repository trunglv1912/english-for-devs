import { useState, type Ref } from "react";
import { ButtonLink } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { LiveRegion } from "@/components/Status/Status";
import { usePhraseReview, useRatePhrase, type PhraseLibrary, type Rating, type ReviewQueue as Queue } from "@/platform/api/queries";
import { attemptFor, REVIEW_NOTICE, saveNotice, type Attempt } from "@/platform/api/retry";
import { t, tPlural } from "@/platform/copy";
import { useFocusOnLaterChange } from "@/platform/effects";
import { PageError } from "@/features/session/SessionGate";
import { EmptyTopic } from "@/features/phrases/EmptyTopic";
import { LeechNotice } from "@/features/phrases/LeechNotice";
import { phrasesHref } from "@/features/phrases/phrases";
import { ReviewCard } from "@/features/phrases/ReviewCard";
import styles from "./library.module.css";

type ReviewQueueProps = { library: PhraseLibrary; topic: string | null; onTopic: (topic: string) => void };

export function ReviewQueue({ library, topic, onTopic }: ReviewQueueProps) {
  const queue = usePhraseReview(topic);
  const rate = useRatePhrase();
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const paused = rate.data?.paused ?? null;
  const card = queue.data?.cards[0];
  const shown = paused ? `paused:${paused.card_id}` : (card?.id ?? "empty");
  const focusRef = useFocusOnLaterChange<HTMLParagraphElement & HTMLHeadingElement>(queue.data ? shown : null);
  const notice = saveNotice(rate.error, REVIEW_NOTICE);

  const onRate = (rating: Rating) => {
    if (!card || rate.isPending) return;
    const next = attemptFor(attempt, card.id, rate.error);
    setAttempt(next);
    rate.mutate({ review: { id: next.id, card_id: card.id, rating }, topic });
  };

  return (
    <>
      <LiveRegion tone={notice.tone}>{notice.text}</LiveRegion>
      {queue.isError && !queue.data && <PageError onRetry={() => void queue.refetch()} />}
      {!queue.data && !queue.isError && <Skeleton label={t("common.loading")} shape="card" />}
      {paused && <LeechNotice paused={paused} headingRef={focusRef} aboveTabs onContinue={rate.reset} />}
      {!paused && card && queue.data && (
        <ReviewCard
          key={card.id}
          card={card}
          place={{ kind: "outside", left: tPlural("phrases.queue.left", queue.data.due, { count: queue.data.due }) }}
          promptRef={focusRef}
          saving={rate.isPending}
          aboveTabs
          onRate={onRate}
        />
      )}
      {!paused && !card && queue.data && <QueueEmpty queue={queue.data} library={library} textRef={focusRef} onTopic={onTopic} />}
    </>
  );
}

type QueueEmptyProps = { queue: Queue; library: PhraseLibrary; textRef: Ref<HTMLParagraphElement>; onTopic: (topic: string) => void };

function QueueEmpty({ queue, library, textRef, onTopic }: QueueEmptyProps) {
  if (queue.topic !== null && queue.suggestion !== null) {
    return <EmptyTopic text={t("phrases.empty.topicDue", { topic: queue.topic, other: queue.suggestion })} other={queue.suggestion} textRef={textRef} onTopic={onTopic} />;
  }
  const days = queue.next_due_days;
  return (
    <section className={styles.empty}>
      <p ref={textRef} tabIndex={-1} className={styles.emptyText}>
        {t(library.started === 0 ? "phrases.queue.noCards" : "phrases.queue.done")}
      </p>
      {days !== null && days > 0 && <p className={styles.emptyNote}>{tPlural("phrases.queue.next", days, { days })}</p>}
      <DockedAction aboveTabs>
        <ButtonLink href={phrasesHref("library", queue.topic)} variant="secondary" block>
          {t("phrases.queue.toLibrary")}
        </ButtonLink>
      </DockedAction>
    </section>
  );
}
