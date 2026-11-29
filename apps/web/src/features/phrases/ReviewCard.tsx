import { useId, useState, type ReactNode, type Ref } from "react";
import { Button } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import type { Rating, ReviewCard as Card } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { useFocusOnMount } from "@/platform/effects";
import { RatingButtons } from "@/features/phrases/RatingButtons";
import styles from "./phrases.module.css";

export type Progress = { label: string; text: string; position: number; total: number };

type ReviewCardProps = {
  card: Card;
  progress: Progress;
  promptRef: Ref<HTMLParagraphElement>;
  saving: boolean;
  status: ReactNode;
  onRate: (rating: Rating) => void;
};

export function ReviewCard({ card, progress, promptRef, saving, status, onRate }: ReviewCardProps) {
  const [revealed, setRevealed] = useState(false);
  const [typed, setTyped] = useState("");
  const promptId = useId();
  const produce = card.direction === "produce";
  return (
    <section aria-labelledby={promptId} className={styles.card}>
      <p className={styles.kicker}>{t("phrases.review.kicker", { topic: card.topic })}</p>
      <p
        role="progressbar"
        aria-label={progress.label}
        aria-valuemin={0}
        aria-valuemax={progress.total}
        aria-valuenow={progress.position}
        aria-valuetext={progress.text}
        className={styles.count}
      >
        {t("phrases.review.countTopic", { count: progress.text, topic: card.topic })}
      </p>
      <div className={styles.promptBlock}>
        <p id={promptId} className={styles.promptLabel}>
          {t(produce ? "phrases.review.produce" : "phrases.review.recognise")}
        </p>
        <p ref={promptRef} tabIndex={-1} className={styles.prompt} lang={produce ? "vi" : undefined}>
          {produce ? card.meaning_vi : <Term card={card} />}
        </p>
      </div>
      {produce && (
        <label className={styles.typeField}>
          {t("phrases.review.typeFirst")}
          <textarea
            rows={2}
            value={typed}
            placeholder={t("phrases.review.typePlaceholder")}
            onChange={(event) => setTyped(event.target.value)}
            className={styles.textarea}
          />
        </label>
      )}
      {revealed && <Answer card={card} />}
      {status}
      <DockedAction>
        {revealed ? (
          <RatingButtons intervals={card.intervals} disabled={saving} onRate={onRate} />
        ) : (
          <Button block onClick={() => setRevealed(true)}>
            {t("phrases.review.reveal")}
          </Button>
        )}
      </DockedAction>
    </section>
  );
}

function Term({ card }: { card: Card }) {
  return (
    <span className={styles.term}>
      <span>{card.term}</span>
      <span className={styles.pos}>{card.pos}</span>
    </span>
  );
}

function Answer({ card }: { card: Card }) {
  const ref = useFocusOnMount<HTMLElement>();
  return (
    <section ref={ref} tabIndex={-1} role="status" aria-label={t("phrases.review.answer")} className={styles.answer}>
      <div className={styles.answerMain}>
        <Term card={card} />
        <span lang="vi" className={styles.meaning}>
          {card.meaning_vi}
        </span>
      </div>
      <div className={styles.answerMore}>
        <span>{card.example}</span>
        {card.collocations.length > 0 && <span className={styles.collocations}>{card.collocations.join(" · ")}</span>}
      </div>
      <p className={styles.source}>{t("phrases.review.source.starter", { seen: card.seen })}</p>
    </section>
  );
}
