"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { Button, ButtonLink } from "@/components/Button/Button";
import { Card } from "@/components/Card/Card";
import { CenteredPage } from "@/components/Page/Page";
import { Loading, LiveRegion } from "@/components/Status/Status";
import { api, ApiError, call } from "@/platform/api/client";
import { t } from "@/platform/copy";
import { shortDate } from "@/platform/format";
import styles from "./deletion.module.css";

function isGone(error: unknown): boolean {
  return error instanceof ApiError && error.status === 410;
}

export function DeleteConfirmView({ token }: { token: string }) {
  const preview = useQuery({
    queryKey: ["deletion-preview", token],
    queryFn: () => call(api.POST("/api/me/deletion/confirm/preview", { body: { token } })),
    enabled: token.length > 0,
    retry: false,
    staleTime: Infinity,
  });
  const confirm = useMutation({
    mutationFn: () => call(api.POST("/api/me/deletion/confirm", { body: { token } })),
  });

  if (!token || isGone(preview.error) || isGone(confirm.error)) {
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
        {preview.isPending && <Loading label={t("settings.deletion.checking")} />}
        {preview.isError && <LiveRegion tone="error">{t("settings.deletion.error")}</LiveRegion>}
        {preview.data && (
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
            <p className={styles.muted}>{t("settings.deletion.account", { email: preview.data.email })}</p>
            <LiveRegion tone="error">{confirm.isError ? t("common.saveError") : ""}</LiveRegion>
          </div>
        )}
      </Card>
    </CenteredPage>
  );
}
