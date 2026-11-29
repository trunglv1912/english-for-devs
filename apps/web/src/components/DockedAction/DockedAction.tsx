import type { ReactNode } from "react";
import styles from "./DockedAction.module.css";

type DockedActionProps = { children: ReactNode; aboveTabs?: boolean; phoneOnly?: boolean };

export function DockedAction({ children, aboveTabs = false, phoneOnly = false }: DockedActionProps) {
  const classes = [styles.dock, aboveTabs ? styles.aboveTabs : "", phoneOnly ? styles.phoneOnly : ""].filter(Boolean).join(" ");
  return (
    <div className={classes} data-dock={aboveTabs ? "tabs" : "page"}>
      {children}
    </div>
  );
}
