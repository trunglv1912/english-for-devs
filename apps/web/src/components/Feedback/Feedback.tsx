import { useFocusOnMount } from "@/platform/effects";
import styles from "./Feedback.module.css";

type FeedbackProps = {
  tone: "good" | "bad" | "neutral";
  head: string;
  sentence: string;
  yours?: string | null;
  why?: string | null;
  rule?: { label: string; text: string } | null;
};

export function Feedback({ tone, head, sentence, yours, why, rule }: FeedbackProps) {
  const ref = useFocusOnMount<HTMLDivElement>();
  return (
    <div ref={ref} tabIndex={-1} role="status" className={`${styles.feedback} ${styles[tone]}`}>
      <strong className={styles.head}>{head}</strong>
      <span className={styles.sentence}>{sentence}</span>
      {yours && <span className={styles.small}>{yours}</span>}
      {why && (
        <span lang="vi" className={styles.why}>
          {why}
        </span>
      )}
      {rule && (
        <span className={styles.small}>
          <b>{rule.label}</b> {rule.text}
        </span>
      )}
    </div>
  );
}
