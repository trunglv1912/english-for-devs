import Link from "next/link";
import styles from "./SubNav.module.css";

export type SubNavItem = { key: string; label: string; href: string };

export function SubNav({ label, items, current }: { label: string; items: SubNavItem[]; current: string }) {
  return (
    <nav aria-label={label} className={styles.subnav}>
      <ul className={styles.items}>
        {items.map((item) => (
          <li key={item.key}>
            <Link href={item.href} aria-current={item.key === current ? "page" : undefined} className={styles.link}>
              {item.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
