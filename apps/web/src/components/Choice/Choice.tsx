import { useId } from "react";
import styles from "./Choice.module.css";

export type Choice = { value: string; label: string; hint?: string | null; lang?: string };

type ChoiceProps = {
  legend: string;
  choices: Choice[];
  value: string;
  onChange: (value: string) => void;
  hideLegend?: boolean;
  columns?: "auto" | "one" | "two";
};

export function RadioCards({ legend, choices, value, onChange, hideLegend = false, columns = "one" }: ChoiceProps) {
  const name = useId();
  return (
    <fieldset className={`${styles.fieldset} ${styles[columns]}`}>
      <legend className={hideLegend ? "visuallyHidden" : styles.legend}>{legend}</legend>
      {choices.map((choice) => (
        <label key={choice.value} className={styles.card}>
          <input
            type="radio"
            name={name}
            value={choice.value}
            checked={choice.value === value}
            onChange={() => onChange(choice.value)}
            className={styles.radio}
          />
          <span lang={choice.lang}>
            <span className={styles.cardLabel}>{choice.label}</span>
            {choice.hint && <span className={styles.cardHint}>{choice.hint}</span>}
          </span>
        </label>
      ))}
    </fieldset>
  );
}

export function Segmented({ legend, choices, value, onChange, hideLegend = false }: Omit<ChoiceProps, "columns">) {
  const name = useId();
  return (
    <div className={hideLegend ? styles.segmentBare : styles.segmentRow}>
      <span id={`${name}-label`} className={hideLegend ? "visuallyHidden" : styles.segmentLegend}>
        {legend}
      </span>
      <span role="radiogroup" aria-labelledby={`${name}-label`} className={styles.segments}>
        {choices.map((choice) => (
          <label key={choice.value} className={styles.segment}>
            <input
              type="radio"
              name={name}
              value={choice.value}
              checked={choice.value === value}
              onChange={() => onChange(choice.value)}
              className={styles.segmentInput}
            />
            <span>{choice.label}</span>
          </label>
        ))}
      </span>
    </div>
  );
}
