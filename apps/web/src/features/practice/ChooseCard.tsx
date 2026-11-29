import { useId } from "react";
import { OptionButton, type OptionMark } from "@/components/OptionButton/OptionButton";
import type { PracticeAnswer, PracticeItem } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { correctOption } from "@/features/practice/practice";
import styles from "./practice.module.css";

type CardProps = { item: PracticeItem; value: string; answer: PracticeAnswer | null; onChange: (value: string) => void };

function markOf(option: string, value: string, right: string | null, answered: boolean): OptionMark {
  if (!answered) return null;
  if (option === right) return "right";
  return option === value ? "wrong" : "faded";
}

export function ChooseCard({ item, value, answer, onChange }: CardProps) {
  const name = useId();
  const right = answer && (answer.outcome === "wrong" ? correctOption(item, answer.sentence) : value);
  return (
    <div role="radiogroup" aria-label={t("practice.card.choose")} className={styles.options}>
      {item.options.map((option) => (
        <OptionButton
          key={option}
          name={name}
          label={option}
          checked={option === value}
          disabled={answer !== null}
          mark={markOf(option, value, right, answer !== null)}
          onChange={() => onChange(option)}
        />
      ))}
    </div>
  );
}
