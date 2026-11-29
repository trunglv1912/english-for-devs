import type { KeyboardEvent } from "react";
import styles from "./Segmented.module.css";

export type Segment = { key: string; label: string };

type SegmentedProps = { label: string; idPrefix: string; panelId: string; items: Segment[]; selected: string; onSelect: (key: string) => void };

export const segmentId = (idPrefix: string, key: string) => `${idPrefix}-${key}`;

const STEPS: Record<string, number> = { ArrowRight: 1, ArrowLeft: -1 };

function targetIndex(key: string, index: number, count: number): number | null {
  if (key === "Home") return 0;
  if (key === "End") return count - 1;
  const step = STEPS[key];
  return step === undefined ? null : (index + step + count) % count;
}

export function Segmented({ label, idPrefix, panelId, items, selected, onSelect }: SegmentedProps) {
  const move = (event: KeyboardEvent<HTMLDivElement>) => {
    const index = targetIndex(event.key, items.findIndex((item) => item.key === selected), items.length);
    const target = index === null ? undefined : items[index];
    if (!target) return;
    event.preventDefault();
    onSelect(target.key);
    document.getElementById(segmentId(idPrefix, target.key))?.focus();
  };
  return (
    <div role="tablist" aria-label={label} className={styles.segmented} onKeyDown={move}>
      {items.map((item) => {
        const active = item.key === selected;
        return (
          <button
            key={item.key}
            id={segmentId(idPrefix, item.key)}
            type="button"
            role="tab"
            aria-selected={active}
            aria-controls={panelId}
            tabIndex={active ? 0 : -1}
            className={styles.segment}
            onClick={() => onSelect(item.key)}
          >
            {item.label}
          </button>
        );
      })}
    </div>
  );
}
