import styles from "./Chips.module.css";

export type Chip = { key: string; label: string };

type ChipsProps = { label: string; items: Chip[]; selected: string; onSelect: (key: string) => void };

export function Chips({ label, items, selected, onSelect }: ChipsProps) {
  return (
    <div role="group" aria-label={label} className={styles.chips}>
      {items.map((item) => (
        <button key={item.key} type="button" aria-pressed={item.key === selected} className={styles.chip} onClick={() => onSelect(item.key)}>
          {item.label}
        </button>
      ))}
    </div>
  );
}
