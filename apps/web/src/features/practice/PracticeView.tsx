"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, ButtonLink } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { ApiError } from "@/platform/api/client";
import { usePracticeSets, useStartSet, type PracticeRun, type PracticeSet, type PracticeSets } from "@/platform/api/queries";
import { t, tPlural } from "@/platform/copy";
import { useFocusOnMount, useStartOnce } from "@/platform/effects";
import { LearnNav } from "@/features/learn/LearnNav";
import { AppPage } from "@/features/session/AppPage";
import { PageError } from "@/features/session/SessionGate";
import { RunView } from "@/features/practice/RunView";
import { defaultSet, findSet, setCount, setHref, setName, skillsLine, startLabel } from "@/features/practice/sets";
import styles from "./sets.module.css";

function PracticeFromUrl() {
  const setId = useSearchParams().get("set");
  return (
    <AppPage section="learn" wide>
      {() => <PracticeContent setId={setId} />}
    </AppPage>
  );
}

export function PracticeView() {
  return (
    <Suspense>
      <PracticeFromUrl />
    </Suspense>
  );
}

type Finished = { setId: string; run: PracticeRun; cameBack: number };

function PracticeContent({ setId }: { setId: string | null }) {
  const sets = usePracticeSets();
  const router = useRouter();
  const [result, setResult] = useState<Finished | null>(null);
  const [seen, setSeen] = useState(setId);
  if (seen !== setId) {
    setSeen(setId);
    if (setId !== null) setResult(null);
  }
  const open = setId ?? result?.setId ?? null;
  const finish = (finished: Finished) => {
    setResult(finished);
    router.replace("/learn/practice/", { scroll: false });
  };
  return (
    <div className={styles.practice}>
      <LearnNav current="practice" />
      <header className={open ? styles.wideOnly : undefined}>
        <h1 className={styles.title}>{t("practice.title")}</h1>
        <p className={styles.lead}>{t("practice.lead")}</p>
      </header>
      {sets.isError && !sets.data ? (
        <PageError onRetry={() => void sets.refetch()} />
      ) : (
        <div className={styles.layout}>
          <div className={open ? `${styles.column} ${styles.wideOnly}` : styles.column}>
            {sets.data ? <SetList sets={sets.data} selected={open} /> : <Skeleton label={t("common.loading")} shape="card" />}
          </div>
          <div className={styles.panelColumn}>
            {sets.data && result && <SetResult sets={sets.data} {...result} onBack={() => setResult(null)} />}
            {sets.data && !result && setId && <SetRun key={setId} setId={setId} sets={sets.data} onFinish={finish} />}
            {sets.data && !result && !setId && <FirstSet sets={sets.data} />}
            {!sets.data && <Skeleton label={t("common.loading")} shape="card" />}
          </div>
        </div>
      )}
    </div>
  );
}

function SetList({ sets, selected }: { sets: PracticeSets; selected: string | null }) {
  const missed = sets.missed;
  return (
    <>
      {missed.questions > 0 ? (
        <Link href={setHref(missed.id)} aria-current={selected === missed.id ? "true" : undefined} className={styles.missed}>
          <MissedText set={missed} />
        </Link>
      ) : (
        <div className={styles.missed}>
          <MissedText set={missed} />
        </div>
      )}
      <section aria-labelledby="sets-heading" className={styles.sets}>
        <h2 id="sets-heading" className={styles.heading}>
          {t("practice.sets.heading")}
        </h2>
        {sets.sets.length > 0 ? (
          <ul className={styles.rows}>
            {sets.sets.map((set) => (
              <li key={set.id}>
                <Link href={setHref(set.id)} aria-current={selected === set.id ? "true" : undefined} className={styles.row}>
                  <span className={styles.rowText}>
                    <span className={styles.rowName}>{setName(set)}</span>
                    <span className={styles.rowSkills}>{skillsLine(set)}</span>
                  </span>
                  <span className={styles.rowCount}>{setCount(set)}</span>
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className={styles.muted}>{t("practice.sets.empty")}</p>
        )}
      </section>
      <p className={styles.note}>{t("practice.sets.note")}</p>
    </>
  );
}

function MissedText({ set }: { set: PracticeSet }) {
  const has = set.questions > 0;
  return (
    <>
      <span className={styles.missedHead}>
        <span className={styles.missedTitle}>{t("practice.missed.title")}</span>
        {has && <span className={styles.missedDue}>{set.run ? setCount(set) : tPlural("practice.missed.due", set.questions, { count: set.questions })}</span>}
      </span>
      {has && <span className={styles.missedSkills}>{skillsLine(set)}</span>}
      <span className={styles.missedNote}>{has ? t("practice.missed.note", { minutes: set.minutes }) : t("practice.missed.empty")}</span>
    </>
  );
}

function FirstSet({ sets }: { sets: PracticeSets }) {
  const first = defaultSet(sets);
  return first ? <StartCard set={first} /> : null;
}

function StartCard({ set }: { set: PracticeSet }) {
  return (
    <section aria-labelledby="start-title" className={styles.start}>
      <div className={styles.startText}>
        <h2 id="start-title" className={styles.panelTitle}>
          {setName(set)}
        </h2>
        <p className={styles.muted}>{skillsLine(set)}</p>
        <p className={styles.muted}>{setCount(set)}</p>
      </div>
      <DockedAction aboveTabs>
        <ButtonLink href={setHref(set.id)} block>
          {startLabel(set)}
        </ButtonLink>
      </DockedAction>
    </section>
  );
}

type SetRunProps = { setId: string; sets: PracticeSets; onFinish: (finished: Finished) => void };

function SetRun({ setId, sets, onFinish }: SetRunProps) {
  const start = useStartSet(setId);
  useStartOnce(start.mutate);
  const set = findSet(sets, setId);
  const title = set ? setName(set) : setName({ kind: setId === "missed" ? "missed" : "level", level: setId });
  if (start.isError) return <StartFailed error={start.error} onRetry={() => start.mutate()} />;
  if (!start.data) return <Skeleton label={t("common.loading")} shape="card" />;
  return (
    <section aria-label={title} className={styles.panel}>
      <RunView key={start.data.id} run={start.data} aboveTabs title={title} onFinish={(run, cameBack) => onFinish({ setId, run, cameBack })} />
    </section>
  );
}

function StartFailed({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const ref = useFocusOnMount<HTMLParagraphElement>();
  const nothing = error instanceof ApiError && error.code === "nothing_to_practise";
  const unknown = error instanceof ApiError && error.status === 404;
  return (
    <section className={styles.panel}>
      <p ref={ref} tabIndex={-1} role={nothing || unknown ? undefined : "alert"} className={styles.message}>
        {t(nothing ? "practice.missed.empty" : unknown ? "practice.start.unknown" : "practice.start.error")}
      </p>
      <DockedAction aboveTabs>
        {!nothing && !unknown && (
          <Button block onClick={onRetry}>
            {t("common.retry")}
          </Button>
        )}
        <ButtonLink href="/learn/practice/" variant={nothing || unknown ? "primary" : "secondary"} block>
          {t("practice.result.back")}
        </ButtonLink>
      </DockedAction>
    </section>
  );
}

function SetResult({ setId, sets, run, cameBack, onBack }: Finished & { sets: PracticeSets; onBack: () => void }) {
  const ref = useFocusOnMount<HTMLHeadingElement>();
  const misses = setId === sets.missed.id ? 0 : sets.missed.questions;
  return (
    <section aria-labelledby="result-title" className={styles.panel}>
      <h2 id="result-title" ref={ref} tabIndex={-1} className={styles.resultTitle}>
        {t("practice.result.title")}
      </h2>
      <p className={styles.score}>{t("practice.result.score", { right: run.right, total: run.total })}</p>
      {cameBack > 0 && <p className={styles.muted}>{tPlural("practice.result.returned", cameBack, { count: cameBack })}</p>}
      <DockedAction aboveTabs>
        {misses > 0 && (
          <ButtonLink href={setHref(sets.missed.id)} block>
            {tPlural("practice.result.misses", misses, { count: misses })}
          </ButtonLink>
        )}
        <Button variant={misses > 0 ? "secondary" : "primary"} block onClick={onBack}>
          {t("practice.result.back")}
        </Button>
      </DockedAction>
    </section>
  );
}
