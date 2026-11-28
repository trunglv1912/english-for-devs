"use client";

import { useMutation } from "@tanstack/react-query";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { Button, ButtonLink } from "@/components/Button/Button";
import { Card } from "@/components/Card/Card";
import { CenteredPage } from "@/components/Page/Page";
import { Loading, LiveRegion } from "@/components/Status/Status";
import { api, call } from "@/platform/api/client";
import { t } from "@/platform/copy";
import { shortDate } from "@/platform/format";
import { rememberEmail } from "@/platform/navigation";
import { LinkCheckFailed } from "@/features/auth/LinkCheckFailed";
import { isDeadLink, useLinkPreview } from "@/features/auth/useLinkPreview";
import styles from "./deletion.module.css";

function DeleteConfirmFromUrl() {
  return <DeleteConfirmView token={useSearchParams().get("t") ?? ""} />;
}

export function DeleteConfirmPage() {
  return (
    <Suspense>
      <DeleteConfirmFromUrl />
    </Suspense>
  );
}

export function DeleteConfirmView({ token }: { token: string }) {
  const preview = useLinkPreview("/api/me/deletion/confirm/preview", token);
  const confirm = useMutation({
    mutationFn: () => call(api.POST("/api/me/deletion/confirm", { body: { token } })),
    onSuccess: () => {
      if (preview.email) rememberEmail(preview.email);
    },
  });

  if (preview.state === "dead" || isDeadLink(confirm.error)) {
    return (
      <CenteredPage>
        <Card>
          <div className={styles.stack}>
            <h1 className={styles.heading}>{t("auth.expired.title")}</h1>
            <p className={styles.secondary}>{t("settings.deletion.expiredBody")}</p>
            <span>
              <ButtonLink href="/settings/">{t("settings.deletion.toSettings")}</ButtonLink>
            </span>
          </div>
        </Card>
      </CenteredPage>
    );
  }

  if (confirm.data) {
    return (
      <CenteredPage>
        <Card>
          <div className={styles.stack} role="status">
            <h1 className={styles.heading}>{t("settings.deletion.scheduled", { date: shortDate(confirm.data.due_at) })}</h1>
            <p className={styles.secondary}>{t("settings.deletion.scheduledBody")}</p>
            <span>
              <ButtonLink href="/signin/">{t("settings.deletion.signIn")}</ButtonLink>
            </span>
          </div>
        </Card>
      </CenteredPage>
    );
  }

  return (
    <CenteredPage>
      <Card labelledBy="delete-title">
        {preview.state === "checking" && <Loading label={t("settings.deletion.checking")} />}
        {preview.state === "failed" && <LinkCheckFailed message="settings.deletion.error" onRetry={preview.retry} />}
        {preview.email && (
          <div className={styles.stack}>
            <h1 id="delete-title" className={styles.heading}>
              {t("settings.deletion.title")}
            </h1>
            <p className={styles.secondary}>{t("settings.deletion.body")}</p>
            <span>
              <Button variant="danger" disabled={confirm.isPending} onClick={() => confirm.mutate()}>
                {confirm.isPending ? t("settings.deletion.deleting") : t("settings.deletion.confirm")}
              </Button>
            </span>
            <p className={styles.muted}>{t("settings.deletion.account", { email: preview.email })}</p>
            <LiveRegion tone="error">{confirm.isError ? t("common.saveError") : ""}</LiveRegion>
          </div>
        )}
      </Card>
    </CenteredPage>
  );
}
