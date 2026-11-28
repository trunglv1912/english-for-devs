import type { ReactNode } from "react";
import styles from "./Status.module.css";

type StatusProps = { children?: ReactNode; tone?: "neutral" | "success" | "error"; className?: string };

export function LiveRegion({ children, tone = "neutral", className = "" }: StatusProps) {
  return (
    <p role="status" aria-live="polite" className={`${styles.live} ${styles[tone]} ${className}`}>
      {children}
    </p>
  );
}

export function Notice({ title, body, action }: { title: string; body?: string; action?: ReactNode }) {
  return (
    <div role="alert" className={styles.notice}>
      <p className={styles.noticeTitle}>{title}</p>
      {body && <p className={styles.noticeBody}>{body}</p>}
      {action}
    </div>
  );
}

export function Loading({ label }: { label: string }) {
  return (
    <p role="status" className={styles.loading}>
      <span className={styles.spinner} aria-hidden="true" />
      {label}
    </p>
  );
}
