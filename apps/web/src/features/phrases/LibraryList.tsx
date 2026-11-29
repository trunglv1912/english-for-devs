import { LiveRegion } from "@/components/Status/Status";
import { useResumePhrase, type PhraseLibrary } from "@/platform/api/queries";
import { REVIEW_NOTICE, saveNotice } from "@/platform/api/retry";
import { t } from "@/platform/copy";
import { useFocusAfterRender } from "@/platform/effects";
import { EmptyTopic } from "@/features/phrases/EmptyTopic";
import { isKnownTopic, wordsIn } from "@/features/phrases/phrases";
import { wordTitleId, WordCard } from "@/features/phrases/WordCard";
import styles from "./library.module.css";

type LibraryListProps = { library: PhraseLibrary; topic: string | null; onTopic: (topic: string) => void };

export function LibraryList({ library, topic, onTopic }: LibraryListProps) {
  const resume = useResumePhrase();
  const focusAfterRender = useFocusAfterRender();
  const first = library.topics[0]?.name;
  if (topic !== null && first && !isKnownTopic(library, topic)) {
    return <EmptyTopic text={t("phrases.empty.topic", { topic, other: first })} other={first} onTopic={onTopic} />;
  }
  const notice = resume.data ? { text: t("phrases.word.resumed", { term: resume.data.term }), tone: "neutral" as const } : saveNotice(resume.error, REVIEW_NOTICE);
  const words = wordsIn(library, topic);
  return (
    <>
      <LiveRegion tone={notice.tone}>{notice.text}</LiveRegion>
      <ul className={styles.grid}>
        {words.map((word) => (
          <WordCard
            key={word.item_id}
            word={word}
            resuming={resume.isPending && resume.variables === word.card_id}
            onResume={(cardId) => resume.mutate(cardId, { onSuccess: () => focusAfterRender(wordTitleId(word)) })}
          />
        ))}
      </ul>
    </>
  );
}
