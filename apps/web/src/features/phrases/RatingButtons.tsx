import { useId } from "react";
import type { Rating, ReviewCard } from "@/platform/api/queries";
import { t, tPlural, type CopyKey } from "@/platform/copy";
import styles from "./phrases.module.css";

const RATINGS: { rating: Rating; label: CopyKey; tone: "again" | "neutral" | "good" }[] = [
  { rating: "again", label: "phrases.review.again", tone: "again" },
  { rating: "hard", label: "phrases.review.hard", tone: "neutral" },
  { rating: "good", label: "phrases.review.good", tone: "good" },
  { rating: "easy", label: "phrases.review.easy", tone: "neutral" },
];

export function intervalLabel(rating: Rating, intervals: ReviewCard["intervals"]): string {
  if (rating === "again") return t("phrases.review.today");
  const days = intervals[rating];
  return tPlural("phrases.review.days", days, { days });
}

type RatingButtonsProps = { intervals: ReviewCard["intervals"]; disabled: boolean; onRate: (rating: Rating) => void };

export function RatingButtons({ intervals, disabled, onRate }: RatingButtonsProps) {
  const labelId = useId();
  return (
    <div className={styles.rating}>
      <span id={labelId} className={styles.rateLabel}>
        {t("phrases.review.rate")}
      </span>
      <div role="group" aria-labelledby={labelId} className={styles.rates}>
        {RATINGS.map(({ rating, label, tone }) => (
          <button key={rating} type="button" className={`${styles.rate} ${styles[tone]}`} disabled={disabled} onClick={() => onRate(rating)}>
            <span className={styles.rateName}>{t(label)}</span>
            <span className="visuallyHidden">{t("phrases.review.rateSeparator")}</span>
            <span className={styles.rateWhen}>{intervalLabel(rating, intervals)}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
