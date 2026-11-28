"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, ButtonLink } from "@/components/Button/Button";
import { Card } from "@/components/Card/Card";
import { CenteredPage, Muted } from "@/components/Page/Page";
import { Loading, LiveRegion } from "@/components/Status/Status";
import { api, ApiError, call } from "@/platform/api/client";
import { fetchMe, queryKeys } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { SentView } from "@/features/auth/SentView";
import { useSendLink } from "@/features/auth/useSendLink";
import { homeFor } from "@/features/session/guard";
import styles from "./auth.module.css";

function usePreview(token: string) {
  return useQuery({
    queryKey: ["preview", token],
    queryFn: () => call(api.POST("/api/auth/confirm/preview", { body: { token } })),
    enabled: token.length > 0,
    retry: false,
    staleTime: Infinity,
  });
}

export function ConfirmView({ token }: { token: string }) {
  const preview = usePreview(token);
  const router = useRouter();
  const queryClient = useQueryClient();
  const confirm = useMutation({
    mutationFn: async () => {
      await call(api.POST("/api/auth/confirm", { body: { token } }));
      queryClient.removeQueries({ queryKey: queryKeys.me });
      return queryClient.fetchQuery({ queryKey: queryKeys.me, queryFn: fetchMe });
    },
    onSuccess: (me) => router.replace(homeFor(me.onboarding.done, me.deletion !== null)),
  });
  const linkGone = !token || (preview.error instanceof ApiError && preview.error.status === 410) || (confirm.error instanceof ApiError && confirm.error.status === 410);
  const footer = <Muted center>{t("common.privacyLine")}</Muted>;

  if (linkGone) {
    const known = preview.error instanceof ApiError ? preview.error.email : (preview.data?.email ?? null);
    return (
      <CenteredPage footer={footer}>
        <Card>
          <ExpiredLink email={known} />
        </Card>
      </CenteredPage>
    );
  }

  return (
    <CenteredPage footer={footer}>
      <Card labelledBy="confirm-title">
        {preview.isPending && <Loading label={t("auth.confirm.checking")} />}
        {preview.isError && <LiveRegion tone="error">{t("auth.confirm.error")}</LiveRegion>}
        {preview.data && (
          <div className={styles.stack}>
            <h1 id="confirm-title" className={styles.title}>
              {t("auth.confirm.title")}
            </h1>
            <p className={styles.secondary}>{t("auth.confirm.body")}</p>
            <span>
              <Button onClick={() => confirm.mutate()} disabled={confirm.isPending || confirm.isSuccess}>
                {confirm.isPending || confirm.isSuccess ? t("auth.confirm.signingIn") : t("auth.confirm.continue")}
              </Button>
            </span>
            <p className={styles.muted}>{t("auth.confirm.signingInAs", { email: preview.data.email })}</p>
            <LiveRegion tone="error">{confirm.isError ? t("auth.confirm.error") : ""}</LiveRegion>
          </div>
        )}
      </Card>
    </CenteredPage>
  );
}

function ExpiredLink({ email }: { email: string | null }) {
  const send = useSendLink();
  const [sent, setSent] = useState(false);
  if (sent && email) return <SentView email={email} />;
  return (
    <div className={styles.stack}>
      <h1 className={styles.title}>{t("auth.expired.title")}</h1>
      <p className={styles.secondary}>{t("auth.expired.body")}</p>
      {email ? (
        <>
          <span>
            <Button disabled={send.isPending} onClick={() => send.mutate(email, { onSuccess: () => setSent(true) })}>
              {send.isPending ? t("auth.signIn.sending") : t("auth.expired.sendNew")}
            </Button>
          </span>
          <p className={styles.muted}>{t("auth.expired.to", { email })}</p>
        </>
      ) : (
        <span>
          <ButtonLink href="/signin/">{t("auth.expired.backToSignIn")}</ButtonLink>
        </span>
      )}
      <LiveRegion tone="error">{send.isError ? t("auth.signIn.networkError") : ""}</LiveRegion>
    </div>
  );
}
