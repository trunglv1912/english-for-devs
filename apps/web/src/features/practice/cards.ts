import type { PracticeAnswer, PracticeItem } from "@/platform/api/queries";
import { isRight } from "@/features/practice/practice";
import styles from "./practice.module.css";

export type CardProps = { item: PracticeItem; value: string; answer: PracticeAnswer | null; onChange: (value: string) => void };

export function inputClass(answer: PracticeAnswer | null): string {
  const mark = !answer || answer.outcome === "check" ? "" : isRight(answer.outcome) ? styles.inputRight : styles.inputWrong;
  return `${styles.input} ${mark}`;
}
