import { useId } from "react";
import { t } from "@/platform/copy";
import { inputClass, type CardProps } from "@/features/practice/cards";
import styles from "./practice.module.css";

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
