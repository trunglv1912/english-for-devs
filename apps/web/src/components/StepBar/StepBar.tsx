import styles from "./StepBar.module.css";

export type Step = { n: number; label: string; done: boolean; open: boolean };

type StepBarProps = { label: string; doneLabel: string; steps: Step[]; current: number | null; onSelect?: (n: number) => void };

function stepClass(step: Step, current: number | null): string {
  return [step.done ? styles.done : "", step.n === current ? styles.current : ""].filter(Boolean).join(" ");
}

export function StepBar({ label, doneLabel, steps, current, onSelect }: StepBarProps) {
  return (
    <ol aria-label={label} className={styles.bar}>
      {steps.map((step) => {
        const content = (
          <>
            <span aria-hidden="true" className={styles.track} />
            <span className={styles.text}>
              {step.label}
              {step.done && <span className="visuallyHidden">{doneLabel}</span>}
            </span>
          </>
        );
        return (
          <li key={step.n} aria-current={step.n === current ? "step" : undefined} className={`${styles.step} ${stepClass(step, current)}`}>
            {onSelect && step.open && step.n !== current ? (
              <button type="button" className={styles.button} onClick={() => onSelect(step.n)}>
                {content}
              </button>
            ) : (
              <span className={styles.button}>{content}</span>
            )}
          </li>
        );
      })}
    </ol>
  );
}
