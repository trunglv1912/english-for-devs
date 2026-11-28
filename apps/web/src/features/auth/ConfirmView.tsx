"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, ButtonLink } from "@/components/Button/Button";
import { Card } from "@/components/Card/Card";
import { CenteredPage, Muted } from "@/components/Page/Page";
import { Loading, LiveRegion } from "@/components/Status/Status";
import { api, call } from "@/platform/api/client";
import { queryKeys } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { LinkCheckFailed } from "@/features/auth/LinkCheckFailed";
import { SentView } from "@/features/auth/SentView";
import { isDeadLink, useLinkPreview } from "@/features/auth/useLinkPreview";
import { useSendLink } from "@/features/auth/useSendLink";
import styles from "./auth.module.css";

function ConfirmFromUrl() {
  return <ConfirmView token={useSearchParams().get("t") ?? ""} />;
}

export function ConfirmPage() {
  return (
    <Suspense>
      <ConfirmFromUrl />
    </Suspense>
  );
}

export function ConfirmView({ token }: { token: string }) {
  const preview = useLinkPreview("/api/auth/confirm/preview", token);
  const router = useRouter();
  const queryClient = useQueryClient();
  const confirm = useMutation({
    mutationFn: () => call(api.POST("/api/auth/confirm", { body: { token } })),
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: queryKeys.me });
      router.replace("/");
    },
  });
  const footer = <Muted center>{t("common.privacyLine")}</Muted>;

  if (preview.state === "dead" || isDeadLink(confirm.error)) {
    return (
      <CenteredPage footer={footer}>
        <Card>
          <ExpiredLink email={preview.knownEmail} />
        </Card>
      </CenteredPage>
    );
  }

  return (
    <CenteredPage footer={footer}>
      <Card labelledBy="confirm-title">
        {preview.state === "checking" && <Loading label={t("auth.confirm.checking")} />}
        {preview.state === "failed" && <LinkCheckFailed message="auth.confirm.checkError" onRetry={preview.retry} />}
        {preview.email && (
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
            <p className={styles.muted}>{t("auth.confirm.signingInAs", { email: preview.email })}</p>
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
