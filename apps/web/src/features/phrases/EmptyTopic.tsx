import type { Ref } from "react";
import { Button } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import styles from "./library.module.css";

type EmptyTopicProps = { text: string; other: string; textRef?: Ref<HTMLParagraphElement>; onTopic: (topic: string) => void };

export function EmptyTopic({ text, other, textRef, onTopic }: EmptyTopicProps) {
  return (
    <section className={styles.empty}>
      <p ref={textRef} tabIndex={-1} className={styles.emptyText}>
        {text}
      </p>
      <DockedAction aboveTabs>
        <Button variant="secondary" block onClick={() => onTopic(other)}>
          {other}
        </Button>
      </DockedAction>
    </section>
  );
}
