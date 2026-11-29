import Link from "next/link";
import type { ReactNode } from "react";
import { Brand } from "@/components/Brand/Brand";
import { t, type CopyKey } from "@/platform/copy";
import styles from "./AppShell.module.css";

export type Section = "today" | "learn" | "settings";

const NAV: { key: Section; href: string; label: CopyKey; icon: string }[] = [
  { key: "today", href: "/today/", label: "common.nav.today", icon: "M4 6h16v14H4z M4 10h16 M8 3v5 M16 3v5 M9 15l2 2 4-4" },
  { key: "learn", href: "/learn/tenses/", label: "common.nav.learn", icon: "M4 5a2 2 0 012-2h13v15H6a2 2 0 00-2 2z M4 5v15 M19 18v3H6" },
  { key: "settings", href: "/settings/", label: "common.nav.settings", icon: "M4 7h9 M17 7h3 M4 17h3 M11 17h9 M15 5v4 M9 15v4" },
];

type AppShellProps = { current: Section; banner?: ReactNode; aside?: ReactNode; wide?: boolean; children: ReactNode };

export function AppShell({ current, banner, aside, wide = false, children }: AppShellProps) {
  return (
    <div className={styles.shell}>
      <div className={styles.side}>
        <header className={styles.top}>
          <span className={styles.brand}>
            <Brand />
          </span>
          {aside && <span className={styles.aside}>{aside}</span>}
        </header>
        <nav aria-label={t("common.nav.label")} className={styles.nav}>
          <ul className={styles.links}>
            {NAV.map((item) => (
              <li key={item.key} className={styles.item}>
                <Link href={item.href} className={styles.link} aria-current={item.key === current ? "page" : undefined}>
                  <svg
                    className={styles.icon}
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d={item.icon} />
                  </svg>
                  <span>{t(item.label)}</span>
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </div>
      <main className={styles.main}>
        <div className={wide ? `${styles.content} ${styles.wide}` : styles.content}>
          {banner}
          {children}
        </div>
      </main>
    </div>
  );
}
