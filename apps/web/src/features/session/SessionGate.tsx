"use client";

import type { ReactNode } from "react";
import { Button } from "@/components/Button/Button";
import { CenteredPage } from "@/components/Page/Page";
import { Loading, Notice } from "@/components/Status/Status";
import type { Me } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { useSession } from "@/features/session/useSession";
import type { PageKind } from "@/features/session/guard";

export function PageError({ onRetry }: { onRetry: () => void }) {
  return (
    <Notice
      title={t("common.loadError.title")}
      body={t("common.loadError.body")}
      action={
        <Button variant="secondary" size="medium" onClick={onRetry}>
          {t("common.retry")}
        </Button>
      }
    />
  );
}

type SessionGateProps = { page: Exclude<PageKind, "guest">; hold?: boolean; children: (me: Me) => ReactNode };

export function SessionGate({ page, hold = false, children }: SessionGateProps) {
  const { me, state, redirecting } = useSession(page, hold);
  if (state.status === "error") {
    return (
      <CenteredPage>
        <PageError onRetry={() => void me.refetch()} />
      </CenteredPage>
    );
  }
  if (state.status !== "signedIn" || redirecting || !me.data) {
    return (
      <CenteredPage>
        <Loading label={t("common.loading")} />
      </CenteredPage>
    );
  }
  return children(me.data);
}
