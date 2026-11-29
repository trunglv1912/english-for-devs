import styles from "./Skeleton.module.css";

type SkeletonProps = { label: string; shape: "page" | "card" };

export function Skeleton({ label, shape }: SkeletonProps) {
  return (
    <div role="status" className={`${styles.skeleton} ${styles[shape]}`}>
      <span className="visuallyHidden">{label}</span>
      <span className={styles.title} aria-hidden="true" />
      {[1, 2, 3].map((row) => (
        <span key={row} className={styles.row} aria-hidden="true" />
      ))}
    </div>
  );
}
