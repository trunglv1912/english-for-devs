"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, ButtonLink } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { LiveRegion } from "@/components/Status/Status";
import { SubNav } from "@/components/SubNav/SubNav";
import { useTensePath, useTenseUnit, type Me, type TensePath, type TenseUnit } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { useFocusOnChange } from "@/platform/effects";
import { AppPage } from "@/features/session/AppPage";
import { PageError } from "@/features/session/SessionGate";
import { PathList, pathTitle } from "@/features/tenses/PathList";
import { practiseLabel, StepBody, UnitHeader } from "@/features/tenses/UnitView";
import { firstView, pickUnit, unlockLine, type StepNumber, type View } from "@/features/tenses/tenses";
import { useUnitFlow, type UnitFlow } from "@/features/tenses/useUnitFlow";
import styles from "./tenses.module.css";

function TensesFromUrl() {
  const wanted = useSearchParams().get("unit");
  return (
    <AppPage section="learn" wide>
      {(me) => <TensesContent me={me} wanted={wanted} />}
    </AppPage>
  );
}

export function TensesView() {
  return (
    <Suspense>
      <TensesFromUrl />
    </Suspense>
  );
}

function TensesContent({ me, wanted }: { me: Me; wanted: string | null }) {
  const path = useTensePath();
  const [shown, setShown] = useState<string | null>(null);
  const unitId = path.data ? pickUnit(path.data, wanted ?? shown) : null;
  if (!wanted && unitId && shown === null) setShown(unitId);
  const unit = useTenseUnit(unitId);
  return (
    <div className={styles.tenses}>
      <SubNav label={t("common.nav.learnLabel")} items={[{ key: "tenses", label: t("common.nav.tenses"), href: "/learn/tenses/" }]} current="tenses" />
      <TensesBody
        me={me}
        path={path.data}
        unit={unit.data}
        failed={(path.isError && !path.data) || (unit.isError && !unit.data)}
        onRetry={() => void (path.data ? unit.refetch() : path.refetch())}
      />
    </div>
  );
}

type BodyProps = { me: Me; path: TensePath | undefined; unit: TenseUnit | undefined; failed: boolean; onRetry: () => void };

function TensesBody({ me, path, unit, failed, onRetry }: BodyProps) {
  if (failed) return <PageError onRetry={onRetry} />;
  if (path && path.units.length === 0) {
    return (
      <section aria-labelledby="tenses-empty" className={styles.panel}>
        <h1 id="tenses-empty" className={styles.panelTitle}>
          {t("tenses.unit.empty")}
        </h1>
      </section>
    );
  }
  if (!path || !unit) return <Skeleton label={t("common.loading")} shape="page" />;
  return (
    <div className={styles.layout}>
      <aside aria-labelledby="path-title" className={styles.pathColumn}>
        <h2 id="path-title" className={styles.pathTitle}>
          {pathTitle(path)}
        </h2>
        <PathList path={path} viewing={unit.id} />
      </aside>
      <LearnUnit key={unit.id} unit={unit} path={path} showGloss={me.settings.explanation_lang === "vi"} />
    </div>
  );
}

function LearnUnit({ unit, path, showGloss }: { unit: TenseUnit; path: TensePath; showGloss: boolean }) {
  const [view, setView] = useState<View>(() => firstView(unit));
  const flow = useUnitFlow(unit);
  const headingRef = useFocusOnChange<HTMLHeadingElement>(view);
  const running = view === 3 && flow.run !== null;
  const select = (next: View) => {
    flow.clearResult();
    setView(next);
  };
  return (
    <section aria-labelledby="unit-title" className={styles.unit}>
      <UnitHeader unit={unit} view={view} headingRef={headingRef} onSelect={(n) => select(n as StepNumber)} />
      <LiveRegion tone={flow.noticeTone}>{flow.notice}</LiveRegion>
      <StepBody unit={unit} view={view} flow={flow} showGloss={showGloss} aboveTabs onRunFinish={flow.finish} />
      {!running && <p className={styles.unlock}>{unlockLine(unit)}</p>}
      {!running && (
        <details className={styles.pathDetails}>
          <summary className={styles.summary}>{pathTitle(path)}</summary>
          <PathList path={path} viewing={unit.id} />
        </details>
      )}
      {!running && <LearnAction unit={unit} view={view} flow={flow} onView={select} />}
    </section>
  );
}

type ActionProps = { unit: TenseUnit; view: View; flow: UnitFlow; onView: (view: View) => void };

function LearnAction({ unit, view, flow, onView }: ActionProps) {
  if (view === "done") {
    return unit.unlock.next ? (
      <DockedAction aboveTabs>
        <ButtonLink href={`/learn/tenses/?unit=${unit.unlock.next.id}`} block>
          {t("tenses.unit.continue")}
        </ButtonLink>
      </DockedAction>
    ) : null;
  }
  if (view !== 1 && view !== 4 && unit.practice.count === 0) return null;
  const toPractice = () => flow.practise(() => onView(3));
  const actions: Record<StepNumber, [string, () => void]> = {
    1: [t("tenses.unit.continue"), () => flow.acknowledge(1, () => onView(2))],
    2: [practiseLabel(unit), toPractice],
    3:
      flow.result?.status === "passed"
        ? [t("tenses.unit.continue"), () => onView(4)]
        : [flow.result ? t("tenses.result.again") : practiseLabel(unit), toPractice],
    4: [t("tenses.unit.done"), () => flow.acknowledge(4, () => onView("done"))],
  };
  const [label, run] = actions[view];
  return (
    <DockedAction aboveTabs>
      <Button block disabled={flow.busy} onClick={run}>
        {label}
      </Button>
    </DockedAction>
  );
}
