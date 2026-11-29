"use client";

import { useId, useState, type FormEvent, type Ref } from "react";
import { Button } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Feedback } from "@/components/Feedback/Feedback";
import { ProgressBar } from "@/components/ProgressBar/ProgressBar";
import { LiveRegion } from "@/components/Status/Status";
import { useAnswer, usePracticeRun, useSelfCheck, type PracticeAnswer, type PracticeItem, type PracticeRun } from "@/platform/api/queries";
import { attemptFor, PRACTICE_NOTICE, saveNotice, type Attempt } from "@/platform/api/retry";
import { t, type CopyKey } from "@/platform/copy";
import { useFocusOnChange } from "@/platform/effects";
import { ChooseCard } from "@/features/practice/ChooseCard";
import { FillCard } from "@/features/practice/FillCard";
import { RewriteCard } from "@/features/practice/RewriteCard";
import { feedbackHead, gapAnswer, gapParts, hintOf, isRight } from "@/features/practice/practice";
import styles from "./practice.module.css";

type Shown = { item: PracticeItem; answer: PracticeAnswer; position: number };
type Draft = { item: string; value: string };

type RunViewProps = {
  run: PracticeRun;
  aboveTabs: boolean;
  lastLabel?: CopyKey;
  onFinish: (run: PracticeRun) => void;
  onShown?: (position: number | null) => void;
};

const CARDS = { choose: ChooseCard, fill: FillCard, rewrite: RewriteCard };

export function RunView({ run: initial, aboveTabs, lastLabel = "practice.card.finish", onFinish, onShown }: RunViewProps) {
  const run = usePracticeRun(initial).data ?? initial;
  const [shown, setShown] = useState<Shown | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const item = shown?.item ?? run.item;
  const pending = shown ? null : run.pending;
  const position = shown?.position ?? (item ? run.position : run.total);
  const value = item && draft?.item === item.id ? draft.value : (pending?.yours ?? "");
  const show = (out: { answer: PracticeAnswer }) => {
    if (!item || out.answer.outcome === "check") return;
    setShown({ item, answer: out.answer, position });
    onShown?.(position);
  };
  const answer = useAnswer(run.id, show);
  const selfCheck = useSelfCheck(run.id, show);
  const promptRef = useFocusOnChange<HTMLParagraphElement>(item?.id ?? "done", !initial.pending);
  const error = selfCheck.error ?? answer.error;
  const notice = saveNotice(error, PRACTICE_NOTICE);
  const saving = answer.isPending || selfCheck.isPending;
  const finished = run.status !== "active";

  const check = () => {
    const text = value.trim();
    if (!item || saving || !text) return;
    const next = attemptFor(attempt, item.id, answer.error);
    setAttempt(next);
    selfCheck.reset();
    answer.mutate({ id: next.id, item_id: item.id, answer: text });
  };
  const mark = (right: boolean) => {
    if (!item || !pending || saving) return;
    answer.reset();
    selfCheck.mutate({ answerId: pending.id, right });
  };
  const advance = () => {
    if (saving) return;
    if (finished && (shown || !item)) onFinish(run);
    else {
      setShown(null);
      onShown?.(null);
    }
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (shown || !item) advance();
    else if (!pending) check();
  };

  return (
    <>
      <LiveRegion tone={notice.tone}>{notice.text}</LiveRegion>
      <form key={item?.id ?? "done"} onSubmit={submit} className={styles.card} noValidate>
        <Progress position={position} total={run.total} />
        {item && (
          <ItemBody
            item={item}
            value={value}
            answer={shown?.answer ?? pending}
            promptRef={promptRef}
            onChange={(text) => setDraft({ item: item.id, value: text })}
          />
        )}
        {shown && <AnswerFeedback key={`${shown.answer.id}:${shown.answer.outcome}`} answer={shown.answer} />}
        {pending && <AnswerFeedback key={`${pending.id}:check`} answer={pending} />}
        <DockedAction aboveTabs={aboveTabs}>
          {item?.type === "choose" && !shown && <span className={styles.hint}>{t("practice.card.choose")}</span>}
          {pending ? (
            <div className={styles.pair}>
              <Button variant="secondary" disabled={saving} onClick={() => mark(false)}>
                {t("practice.feedback.notYet")}
              </Button>
              <Button disabled={saving} onClick={() => mark(true)}>
                {t("practice.feedback.matches")}
              </Button>
            </div>
          ) : (
            <Button block type="submit" disabled={saving || (!shown && !!item && !value.trim())}>
              {t(mainLabel(shown !== null || !item, finished, lastLabel))}
            </Button>
          )}
        </DockedAction>
      </form>
    </>
  );
}

function mainLabel(answered: boolean, finished: boolean, lastLabel: CopyKey): CopyKey {
  if (!answered) return "practice.card.check";
  return finished ? lastLabel : "practice.card.next";
}

function Progress({ position, total }: { position: number; total: number }) {
  const text = t("practice.card.count", { position, total });
  return (
    <div className={styles.progress}>
      <ProgressBar value={position} max={total} />
      <span
        role="progressbar"
        aria-label={t("practice.card.progress")}
        aria-valuemin={0}
        aria-valuemax={total}
        aria-valuenow={position}
        aria-valuetext={text}
        className={styles.count}
      >
        {text}
      </span>
    </div>
  );
}

type ItemBodyProps = {
  item: PracticeItem;
  value: string;
  answer: PracticeAnswer | null;
  promptRef: Ref<HTMLParagraphElement>;
  onChange: (value: string) => void;
};

function ItemBody({ item, value, answer, promptRef, onChange }: ItemBodyProps) {
  const promptId = useId();
  const Card = CARDS[item.type];
  return (
    <section aria-labelledby={promptId} className={styles.body}>
      <p id={promptId} ref={promptRef} tabIndex={-1} className={styles.prompt}>
        <Prompt item={item} value={value} answer={answer} />
      </p>
      <Card item={item} value={value} answer={answer} onChange={onChange} />
    </section>
  );
}

function gapText(item: PracticeItem, value: string, answer: PracticeAnswer | null): string {
  if (answer && answer.outcome !== "check") return gapAnswer(item.prompt, answer.sentence) ?? value;
  return item.type === "fill" ? value : "";
}

function Prompt({ item, value, answer }: { item: PracticeItem; value: string; answer: PracticeAnswer | null }) {
  const parts = gapParts(item.prompt);
  if (!parts) return item.prompt;
  const hint = hintOf(item.prompt);
  return (
    <>
      {parts[0]}
      <span className={styles.gap}>{gapText(item, value, answer)}</span>
      {hint && <span className={styles.gapHint}>{hint}</span>}
      {parts[1]}
    </>
  );
}

function AnswerFeedback({ answer }: { answer: PracticeAnswer }) {
  const showYours = answer.outcome !== "right";
  return (
    <Feedback
      tone={answer.outcome === "check" ? "neutral" : isRight(answer.outcome) ? "good" : "bad"}
      head={t(feedbackHead(answer.outcome))}
      sentence={answer.sentence}
      yours={showYours ? t("practice.feedback.yours", { answer: answer.yours }) : null}
      why={answer.outcome === "check" ? null : answer.why_vi}
      rule={answer.outcome === "wrong" && answer.rule_en ? { label: t("practice.feedback.rule"), text: answer.rule_en } : null}
    />
  );
}
