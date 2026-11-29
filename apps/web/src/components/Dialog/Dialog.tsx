import { useId, type ReactNode, type RefObject } from "react";
import styles from "./Dialog.module.css";

type DialogProps = { dialogRef: RefObject<HTMLDialogElement | null>; title: string; body: string; actions: ReactNode; sheet?: boolean };

export function Dialog({ dialogRef, title, body, actions, sheet = false }: DialogProps) {
  const id = useId();
  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={`${id}-title`}
      aria-describedby={`${id}-body`}
      className={sheet ? `${styles.dialog} ${styles.sheet}` : styles.dialog}
    >
      <div className={styles.content}>
        <h2 id={`${id}-title`} className={styles.title}>
          {title}
        </h2>
        <p id={`${id}-body`} className={styles.body}>
          {body}
        </p>
        <div className={styles.actions}>{actions}</div>
      </div>
    </dialog>
  );
}
