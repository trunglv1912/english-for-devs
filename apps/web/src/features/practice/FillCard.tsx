import { useId } from "react";
import type { PracticeAnswer, PracticeItem } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { inputClass } from "@/features/practice/RewriteCard";
import styles from "./practice.module.css";

type CardProps = { item: PracticeItem; value: string; answer: PracticeAnswer | null; onChange: (value: string) => void };

export function FillCard({ value, answer, onChange }: CardProps) {
  const id = useId();
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.fieldLabel}>
        {t("practice.card.fill")}
      </label>
      <input
        id={id}
        type="text"
        value={value}
        readOnly={answer !== null}
        autoComplete="off"
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        maxLength={300}
        aria-invalid={answer?.outcome === "wrong" ? true : undefined}
        onChange={(event) => onChange(event.target.value)}
        className={inputClass(answer)}
      />
    </div>
  );
}
