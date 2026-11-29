import styles from "./SessionBar.module.css";

type SessionBarProps = {
  label: string;
  stepText: string;
  steps: number;
  current: number;
  exitLabel: string;
  finishLabel: string;
  finishDisabled: boolean;
  onExit: () => void;
  onFinish: () => void;
};

export function SessionBar({ label, stepText, steps, current, exitLabel, finishLabel, finishDisabled, onExit, onFinish }: SessionBarProps) {
  return (
    <div role="region" aria-label={label} className={styles.bar}>
      <div className={styles.step}>
        <span className={styles.stepText}>{stepText}</span>
        <span className={styles.dots} aria-hidden="true">
          {Array.from({ length: steps }, (_, index) => (
            <span key={index} className={index < current ? styles.dotOn : styles.dot} />
          ))}
        </span>
      </div>
      <div className={styles.actions}>
        <button type="button" className={styles.exit} onClick={onExit}>
          {exitLabel}
        </button>
        <button type="button" className={styles.finish} disabled={finishDisabled} onClick={onFinish}>
          {finishLabel}
        </button>
      </div>
    </div>
  );
}
