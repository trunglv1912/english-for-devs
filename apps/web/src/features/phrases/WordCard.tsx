import { Button } from "@/components/Button/Button";
import type { LibraryWord } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { stateLine } from "@/features/phrases/phrases";
import styles from "./library.module.css";

const PIPS = [1, 2, 3, 4, 5];

export const wordTitleId = (word: LibraryWord) => `word-${word.item_id}`;

type WordCardProps = { word: LibraryWord; resuming: boolean; onResume: (cardId: string) => void };

export function WordCard({ word, resuming, onResume }: WordCardProps) {
  const state = stateLine(word);
  const pausedCard = word.state === "paused" ? word.card_id : null;
  return (
    <li className={styles.word} data-state={word.state}>
      <p className={styles.top}>
        <span>{word.topic}</span>
        <span>{t("phrases.word.source.starter")}</span>
      </p>
      <h2 id={wordTitleId(word)} tabIndex={-1} className={styles.term}>
        <span>{word.term}</span>
        <span className={styles.pos}>{word.pos}</span>
      </h2>
      <p lang="vi" className={styles.meaning}>
        {word.meaning_vi}
      </p>
      <p className={styles.example}>{word.example}</p>
      <div className={styles.state}>
        {word.strength !== null && word.state !== "paused" && <Strength level={word.strength} />}
        {state && <span className={styles.stateText}>{state}</span>}
        {pausedCard && (
          <Button variant="secondary" size="medium" aria-disabled={resuming} onClick={() => resuming || onResume(pausedCard)}>
            {t("phrases.word.resume")}
          </Button>
        )}
      </div>
    </li>
  );
}

function Strength({ level }: { level: number }) {
  return (
    <span role="img" aria-label={t("phrases.word.strength", { level })} className={styles.pips}>
      {PIPS.map((pip) => (
        <span key={pip} className={pip <= level ? styles.pipOn : styles.pip} />
      ))}
    </span>
  );
}
