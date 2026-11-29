"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, ButtonLink } from "@/components/Button/Button";
import { DockedAction } from "@/components/DockedAction/DockedAction";
import { Skeleton } from "@/components/Skeleton/Skeleton";
import { LiveRegion } from "@/components/Status/Status";
import { SubNav } from "@/components/SubNav/SubNav";
import { useTensePath, useTenseUnit, type Me, type TensePath, type TenseUnit } from "@/platform/api/queries";
import { isGone } from "@/platform/api/retry";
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

type Pin = { wanted: string | null; id: string | null };

function useShownUnit(path: TensePath | undefined, wanted: string | null) {
  const [pin, setPin] = useState<Pin | null>(null);
  const fallback = path ? pickUnit(path, null) : null;
  const kept = pin?.wanted === wanted && (pin.id !== null || fallback === null) ? pin : null;
  const unitId = kept ? kept.id : path ? pickUnit(path, wanted) : null;
  const unit = useTenseUnit(unitId);
  const gone = !unit.data && isGone(unit.error) && fallback !== unitId;
  if (path && (!kept || gone)) setPin({ wanted, id: gone ? fallback : unitId });
  return { unitId, unit, gone };
}

function TensesContent({ me, wanted }: { me: Me; wanted: string | null }) {
  const path = useTensePath();
  const { unitId, unit, gone } = useShownUnit(path.data, wanted);
  return (
    <div className={styles.tenses}>
      <SubNav label={t("common.nav.learnLabel")} items={[{ key: "tenses", label: t("common.nav.tenses"), href: "/learn/tenses/" }]} current="tenses" />
      <TensesBody
        me={me}
        path={path.data}
        unitId={unitId}
        unit={unit.data}
        pathFailed={path.isError && !path.data}
        unitFailed={unit.isError && !unit.data && !gone}
        onRetry={() => void (path.data ? unit.refetch() : path.refetch())}
      />
    </div>
  );
}

type BodyProps = {
  me: Me;
  path: TensePath | undefined;
  unitId: string | null;
  unit: TenseUnit | undefined;
  pathFailed: boolean;
  unitFailed: boolean;
  onRetry: () => void;
};

function TensesBody({ me, path, unitId, unit, pathFailed, unitFailed, onRetry }: BodyProps) {
  if (pathFailed) return <PageError onRetry={onRetry} />;
  if (!path) return <Skeleton label={t("common.loading")} shape="page" />;
  if (path.units.length === 0) {
    return (
      <section aria-labelledby="tenses-empty" className={styles.panel}>
        <h1 id="tenses-empty" className={styles.panelTitle}>
          {t("tenses.unit.empty")}
        </h1>
      </section>
    );
  }
  return (
    <div className={styles.layout}>
      <aside aria-labelledby="path-title" tabIndex={0} className={styles.pathColumn}>
        <h2 id="path-title" className={styles.pathTitle}>
          {pathTitle(path)}
        </h2>
        <PathList path={path} viewing={unitId} followViewing />
      </aside>
      {unit ? (
        <LearnUnit key={unit.id} unit={unit} path={path} showGloss={me.settings.explanation_lang === "vi"} />
      ) : (
        <div className={styles.unit}>{unitFailed ? <PageError onRetry={onRetry} /> : <Skeleton label={t("common.loading")} shape="card" />}</div>
      )}
    </div>
  );
}

function LearnUnit({ unit, path, showGloss }: { unit: TenseUnit; path: TensePath; showGloss: boolean }) {
  const [view, setView] = useState<View>(() => firstView(unit));
  const flow = useUnitFlow(unit);
  const router = useRouter();
  const headingRef = useFocusOnChange<HTMLHeadingElement>(view);
  const running = view === 3 && flow.run !== null;
  const select = (next: View) => {
    flow.clearResult();
    setView(next);
  };
  return (
    <section aria-labelledby="unit-title" className={styles.unit}>
      <UnitHeader unit={unit} view={view} headingRef={running ? undefined : headingRef} onSelect={(n) => select(n as StepNumber)} />
      <LiveRegion tone={flow.notice.tone}>{flow.notice.text}</LiveRegion>
      <StepBody unit={unit} view={view} flow={flow} showGloss={showGloss} aboveTabs />
      {!running && <p className={styles.unlock}>{unlockLine(unit)}</p>}
      {!running && (
        <details className={styles.pathDetails}>
          <summary className={styles.summary}>{pathTitle(path)}</summary>
          <PathList path={path} viewing={unit.id} />
        </details>
      )}
      {!running && <LearnAction unit={unit} view={view} flow={flow} onView={select} onDone={() => router.replace(`/learn/tenses/?unit=${unit.id}`, { scroll: false })} />}
    </section>
  );
}

type ActionProps = { unit: TenseUnit; view: View; flow: UnitFlow; onView: (view: View) => void; onDone: () => void };

function actionFor({ unit, view, flow, onView, onDone }: ActionProps & { view: StepNumber }): [string, () => void] | null {
  const toPractice = () => flow.practise(() => onView(3));
  switch (view) {
    case 1:
      return [t("tenses.unit.continue"), () => flow.acknowledge(1, () => onView(2))];
    case 2:
      return unit.practice.count === 0 ? null : [practiseLabel(unit), toPractice];
    case 3:
      if (unit.practice.count === 0) return null;
      if (flow.result?.status === "passed") return [t("tenses.unit.continue"), () => onView(4)];
      return [flow.result ? t("tenses.result.again") : practiseLabel(unit), toPractice];
    case 4:
      return [
        t("tenses.unit.done"),
        () =>
          flow.acknowledge(4, () => {
            onView("done");
            onDone();
          }),
      ];
  }
}

function LearnAction(props: ActionProps) {
  const { unit, view, flow } = props;
  if (view === "done") {
    return unit.unlock.next ? (
      <DockedAction aboveTabs>
        <ButtonLink href={`/learn/tenses/?unit=${unit.unlock.next.id}`} block>
          {t("tenses.unit.continue")}
        </ButtonLink>
      </DockedAction>
    ) : null;
  }
  const action = actionFor({ ...props, view });
  if (!action) return null;
  const [label, run] = action;
  return (
    <DockedAction aboveTabs>
      <Button block disabled={flow.busy} onClick={run}>
        {label}
      </Button>
    </DockedAction>
  );
}
