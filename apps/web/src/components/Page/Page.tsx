import type { ReactNode } from "react";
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

export function Muted({ children, center = false }: { children: ReactNode; center?: boolean }) {
  return <p className={`${styles.muted} ${center ? styles.center : ""}`}>{children}</p>;
}
