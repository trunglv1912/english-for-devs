import { ProgressBar } from "@/components/ProgressBar/ProgressBar";
import styles from "./SessionHeader.module.css";

type SessionHeaderProps = { leaveLabel: string; progressLabel: string; countText: string; position: number; total: number; onLeave: () => void };

export function SessionHeader({ leaveLabel, progressLabel, countText, position, total, onLeave }: SessionHeaderProps) {
  return (
    <header className={styles.header}>
      <button type="button" aria-label={leaveLabel} className={styles.leave} onClick={onLeave}>
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
          <path d="M6 6l12 12M18 6L6 18" />
        </svg>
      </button>
      <ProgressBar value={position} max={total} />
      <span role="progressbar" aria-label={progressLabel} aria-valuemin={0} aria-valuemax={total} aria-valuenow={position} aria-valuetext={countText} className={styles.count}>
        {countText}
      </span>
    </header>
  );
}
