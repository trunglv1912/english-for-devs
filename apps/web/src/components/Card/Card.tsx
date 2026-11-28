import type { ReactNode } from "react";
import styles from "./Card.module.css";

type CardProps = { children: ReactNode; labelledBy?: string; tone?: "default" | "attention"; as?: "section" | "div" };

export function Card({ children, labelledBy, tone = "default", as: Tag = "section" }: CardProps) {
  return (
    <Tag aria-labelledby={labelledBy} className={`${styles.card} ${tone === "attention" ? styles.attention : ""}`}>
      {children}
    </Tag>
  );
}

export function Stack({ children, gap = "md" }: { children: ReactNode; gap?: "sm" | "md" | "lg" }) {
  return <div className={`${styles.stack} ${styles[gap]}`}>{children}</div>;
}
