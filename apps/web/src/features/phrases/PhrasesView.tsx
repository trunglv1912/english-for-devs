"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Chips } from "@/components/Chips/Chips";
import { Tabs, tabId } from "@/components/Tabs/Tabs";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { usePhraseLibrary, type PhraseLibrary } from "@/platform/api/queries";
import { t, tPlural } from "@/platform/copy";
import { LearnNav } from "@/features/learn/LearnNav";
import { AppPage } from "@/features/session/AppPage";
import { PageError } from "@/features/session/SessionGate";
import { LibraryList } from "@/features/phrases/LibraryList";
import { defaultMode, dueIn, isMode, phrasesHref, type Mode } from "@/features/phrases/phrases";
import { ReviewQueue } from "@/features/phrases/ReviewQueue";
import styles from "./library.module.css";

const MODE_TABS = "phrases-mode";
const PANEL = "phrases-panel";

function PhrasesFromUrl() {
  const params = useSearchParams();
  const mode = params.get("mode");
  return (
    <AppPage section="learn" wide>
      {() => <PhrasesContent mode={isMode(mode) ? mode : null} topic={params.get("topic")} />}
    </AppPage>
  );
}

export function PhrasesView() {
  return (
    <Suspense>
      <PhrasesFromUrl />
    </Suspense>
  );
}

function PhrasesContent({ mode, topic }: { mode: Mode | null; topic: string | null }) {
  const library = usePhraseLibrary();
  return (
    <div className={styles.phrases}>
      <LearnNav current="phrases" />
      {library.isError && !library.data && <PageError onRetry={() => void library.refetch()} />}
      {!library.data && !library.isError && <Skeleton label={t("common.loading")} shape="page" />}
      {library.data && library.data.total === 0 && <EmptyPack />}
      {library.data && library.data.total > 0 && <Phrases library={library.data} asked={mode} topic={topic} />}
    </div>
  );
}

function EmptyPack() {
  return (
    <header className={styles.header}>
      <h1 className={styles.title}>{t("phrases.title")}</h1>
      <p className={styles.count}>{t("phrases.empty.pack")}</p>
    </header>
  );
}

function Phrases({ library, asked, topic }: { library: PhraseLibrary; asked: Mode | null; topic: string | null }) {
  const router = useRouter();
  const [opened] = useState(() => defaultMode(library));
  const mode = asked ?? opened;
  const go = (next: Mode, nextTopic: string | null) => router.replace(phrasesHref(next, nextTopic), { scroll: false });
  const due = dueIn(library, topic);
  return (
    <>
      <header className={styles.header}>
        <h1 className={styles.title}>{t("phrases.title")}</h1>
        <p className={styles.count}>{tPlural("phrases.count", library.total, { total: library.total, started: library.started })}</p>
      </header>
      <div className={styles.controls}>
        <Tabs
          label={t("phrases.mode.label")}
          idPrefix={MODE_TABS}
          panelId={PANEL}
          items={[
            { key: "review", label: t("phrases.mode.review", { count: due }) },
            { key: "library", label: t("phrases.mode.library") },
          ]}
          selected={mode}
          onSelect={(next) => go(isMode(next) ? next : mode, topic)}
        />
        <Chips
          label={t("phrases.topic.label")}
          items={[{ key: "", label: t("phrases.topic.all") }, ...library.topics.map((each) => ({ key: each.name, label: each.name }))]}
          selected={topic ?? ""}
          onSelect={(next) => go(mode, next || null)}
        />
      </div>
      <div id={PANEL} role="tabpanel" aria-labelledby={tabId(MODE_TABS, mode)} className={styles.panel}>
        {mode === "review" ? (
          <ReviewQueue key={topic ?? ""} library={library} topic={topic} onTopic={(next) => go("review", next)} />
        ) : (
          <LibraryList library={library} topic={topic} onTopic={(next) => go("library", next)} />
        )}
      </div>
    </>
  );
}
