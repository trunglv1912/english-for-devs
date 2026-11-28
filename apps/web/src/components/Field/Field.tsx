import { useId, type InputHTMLAttributes, type SelectHTMLAttributes } from "react";
import styles from "./Field.module.css";

type Shared = { label: string; hint?: string; error?: string | null };

function describedBy(id: string, hint?: string, error?: string | null): string | undefined {
  const ids = [hint ? `${id}-hint` : "", error ? `${id}-error` : ""].filter(Boolean);
  return ids.length ? ids.join(" ") : undefined;
}

function Notes({ id, hint, error }: { id: string; hint?: string; error?: string | null }) {
  return (
    <>
      {hint && (
        <span id={`${id}-hint`} className={styles.hint}>
          {hint}
        </span>
      )}
      {error && (
        <span id={`${id}-error`} className={styles.error}>
          {error}
        </span>
      )}
    </>
  );
}

export function TextField({ label, hint, error, ...input }: Shared & InputHTMLAttributes<HTMLInputElement>) {
  const id = useId();
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <input
        id={id}
        className={styles.control}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(id, hint, error)}
        {...input}
      />
      <Notes id={id} hint={hint} error={error} />
    </div>
  );
}

export type SelectOption = { value: string; label: string; lang?: string };

type SelectProps = Shared & SelectHTMLAttributes<HTMLSelectElement> & { options: SelectOption[]; inline?: boolean };

export function SelectField({ label, hint, error, options, inline = false, ...select }: SelectProps) {
  const id = useId();
  return (
    <div className={inline ? styles.row : styles.field}>
      <span className={styles.text}>
        <label htmlFor={id} className={inline ? styles.rowLabel : styles.label}>
          {label}
        </label>
        {inline && <Notes id={id} hint={hint} error={error} />}
      </span>
      <select id={id} className={styles.control} aria-describedby={describedBy(id, hint, error)} {...select}>
        {options.map((option) => (
          <option key={option.value} value={option.value} lang={option.lang}>
            {option.label}
          </option>
        ))}
      </select>
      {!inline && <Notes id={id} hint={hint} error={error} />}
    </div>
  );
}
