import Link from "next/link";
import type { TensePath } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { useScrollIntoView } from "@/platform/effects";
import styles from "./tenses.module.css";

type PathUnit = TensePath["units"][number];

function stateLine(unit: PathUnit): string {
  if (unit.state === "current") return t("tenses.path.state.current", { step: unit.step ?? 1 });
  return t(`tenses.path.state.${unit.state}`);
}

export function pathTitle(path: TensePath): string {
  return t("tenses.path.title", { done: path.done, total: path.total });
}

type PathListProps = { path: TensePath; viewing: string | null; followViewing?: boolean };

export function PathList({ path, viewing, followViewing = false }: PathListProps) {
  const viewingRef = useScrollIntoView<HTMLLIElement>(followViewing ? viewing : null);
  return (
    <ol className={styles.path}>
      {path.units.map((unit) => {
        const content = (
          <>
            <span aria-hidden="true" className={styles.dot} />
            <span className={styles.rowText}>
              <span className={styles.rowName}>{t("tenses.path.unit", { number: unit.number, title: unit.title })}</span>
              <span className={styles.rowState}>{stateLine(unit)}</span>
            </span>
          </>
        );
        return (
          <li key={unit.id} ref={followViewing && unit.id === viewing ? viewingRef : undefined} className={`${styles.row} ${styles[unit.state]}`}>
            {unit.state === "locked" ? (
              <span className={styles.rowInner}>{content}</span>
            ) : (
              <Link href={`/learn/tenses/?unit=${unit.id}`} aria-current={unit.id === viewing ? "true" : undefined} className={styles.rowInner}>
                {content}
              </Link>
            )}
          </li>
        );
      })}
    </ol>
  );
}
