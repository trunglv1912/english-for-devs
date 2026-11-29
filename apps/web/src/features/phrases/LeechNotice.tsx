import { useId, type Ref } from "react";
import { Button, ButtonLink } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import type { PausedCard } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { phrasesHref } from "@/features/phrases/phrases";
import styles from "./phrases.module.css";

type LeechNoticeProps = {
  paused: PausedCard;
  headingRef: Ref<HTMLHeadingElement>;
  aboveTabs?: boolean;
  onContinue: () => void;
  onLibrary?: (href: string) => void;
};

const LIBRARY = phrasesHref("library", null);

export function LeechNotice({ paused, headingRef, aboveTabs = false, onContinue, onLibrary }: LeechNoticeProps) {
  const titleId = useId();
  return (
    <section aria-labelledby={titleId} className={styles.leech}>
      <h2 id={titleId} ref={headingRef} tabIndex={-1} className={styles.leechTitle}>
        {t("phrases.leech.title")}
      </h2>
      <p className={styles.leechBody}>{t("phrases.leech.body", { term: paused.term, lapses: paused.lapses })}</p>
      <DockedAction aboveTabs={aboveTabs}>
        <Button block onClick={onContinue}>
          {t("phrases.leech.continue")}
        </Button>
        {onLibrary ? (
          <Button variant="secondary" block onClick={() => onLibrary(LIBRARY)}>
            {t("phrases.leech.library")}
          </Button>
        ) : (
          <ButtonLink href={LIBRARY} variant="secondary" block>
            {t("phrases.leech.library")}
          </ButtonLink>
        )}
      </DockedAction>
    </section>
  );
}
