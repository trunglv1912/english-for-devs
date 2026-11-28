import type { ReactNode } from "react";
import { Brand } from "@/components/Brand/Brand";
import { Card } from "@/components/Card/Card";
import styles from "./Page.module.css";

type CenteredPageProps = { width?: "narrow" | "wide"; flow?: boolean; aside?: ReactNode; footer?: ReactNode; children: ReactNode };

export function CenteredPage({ width = "narrow", flow = false, aside, footer, children }: CenteredPageProps) {
  return (
    <div className={flow ? `${styles.page} ${styles.flow}` : styles.page}>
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

export function MessagePage({ title, body, actions }: { title: string; body: string; actions: ReactNode }) {
  return (
    <CenteredPage>
      <Card labelledBy="message-title">
        <h1 id="message-title" className={styles.title}>
          {title}
        </h1>
        <p className={styles.body}>{body}</p>
        <div className={styles.actions}>{actions}</div>
      </Card>
    </CenteredPage>
  );
}

export function Muted({ children, center = false }: { children: ReactNode; center?: boolean }) {
  return <p className={`${styles.muted} ${center ? styles.center : ""}`}>{children}</p>;
}
