import type { Lesson as LessonData } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import styles from "./Lesson.module.css";

type MistakeData = LessonData["mistakes"][number];

export function Mistake({ mistake }: { mistake: MistakeData }) {
  return (
    <span className={styles.mistake}>
      <span className={styles.change}>
        <span className="visuallyHidden">{t("tenses.lesson.wrong")}</span>
        <del className={styles.wrong}>{mistake.wrong}</del>
        <span className="visuallyHidden">{t("tenses.lesson.right")}</span>
        <ins className={styles.right}>{mistake.right}</ins>
      </span>
      <span lang="vi" className={styles.why}>
        {mistake.why_vi}
      </span>
    </span>
  );
}

type LessonProps = { lesson: LessonData; title: string; showGloss: boolean; compact?: boolean };

export function Lesson({ lesson, title, showGloss, compact = false }: LessonProps) {
  const watch = lesson.mistakes[0];
  return (
    <article aria-label={t("tenses.lesson.label", { title })} className={styles.lesson}>
      <div className={styles.block}>
        <span className={styles.ruleLabel}>{t("tenses.lesson.rule")}</span>
        <p className={styles.rule}>{lesson.rule_en}</p>
      </div>
      {watch && (
        <div className={`${styles.block} ${styles.watch}`}>
          <span className={styles.watchLabel}>{t("tenses.lesson.watch")}</span>
          <Mistake mistake={watch} />
        </div>
      )}
      <div className={styles.block}>
        <span className={styles.label}>{t("tenses.lesson.pattern")}</span>
        <ul className={styles.segments}>
          {lesson.form.map((line) => (
            <li key={line} className={styles.segment}>
              {line}
            </li>
          ))}
        </ul>
        {showGloss && (
          <p lang="vi" className={styles.gloss}>
            {lesson.rule_vi}
          </p>
        )}
      </div>
      {!compact && lesson.pairs.length > 0 && (
        <div className={styles.block}>
          <span className={styles.label}>{t("tenses.lesson.pairs")}</span>
          {lesson.pairs.map((pair) => (
            <div key={pair.teammate} className={styles.pair}>
              <p className={styles.pairCell}>
                <span className={styles.pairLabel}>{t("tenses.lesson.teammate")}</span>
                <span>{pair.teammate}</span>
              </p>
              <p className={styles.pairCell}>
                <span className={styles.pairLabel}>{t("tenses.lesson.client")}</span>
                <span>{pair.client}</span>
              </p>
            </div>
          ))}
        </div>
      )}
    </article>
  );
}
