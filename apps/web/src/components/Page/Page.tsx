import type { ReactNode, Ref } from "react";
import { Brand } from "@/components/Brand/Brand";
import styles from "./Page.module.css";

type CenteredPageProps = { width?: "narrow" | "wide"; aside?: ReactNode; footer?: ReactNode; children: ReactNode };

export function CenteredPage({ width = "narrow", aside, footer, children }: CenteredPageProps) {
  return (
    <div className={styles.page}>
      <main className={`${styles.main} ${styles[width]}`}>
        <div className={styles.header}>
          <Brand />
          {aside}
        </div>
        {children}
        {footer}
      </main>
    </div>
  );
}

export function Heading({
  id,
  title,
  subtitle,
  headingRef,
  level = 1,
}: {
  id?: string;
  title: string;
  subtitle?: ReactNode;
  headingRef?: Ref<HTMLHeadingElement>;
  level?: 1 | 2;
}) {
  const Tag = level === 1 ? "h1" : "h2";
  return (
    <div className={styles.heading}>
      <Tag id={id} ref={headingRef} tabIndex={headingRef ? -1 : undefined} className={styles.title}>
        {title}
      </Tag>
      {subtitle && <p className={styles.subtitle}>{subtitle}</p>}
    </div>
  );
}

export function Muted({ children, center = false }: { children: ReactNode; center?: boolean }) {
  return <p className={`${styles.muted} ${center ? styles.center : ""}`}>{children}</p>;
}
