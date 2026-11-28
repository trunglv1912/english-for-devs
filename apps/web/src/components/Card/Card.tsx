import type { ReactNode } from "react";
import styles from "./Card.module.css";

export function Card({ children, labelledBy }: { children: ReactNode; labelledBy?: string }) {
  return (
    <section aria-labelledby={labelledBy} className={styles.card}>
      {children}
    </section>
  );
}
