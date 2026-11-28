"use client";

import { Button, ButtonLink } from "@/components/Button/Button";
import { MessagePage } from "@/components/Page/Page";
import { t } from "@/platform/copy";

export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  return (
    <MessagePage
      title={t("common.error.title")}
      body={t("common.error.body")}
      actions={
        <>
          <Button onClick={reset}>{t("common.retry")}</Button>
          <ButtonLink href="/" variant="secondary">
            {t("common.goHome")}
          </ButtonLink>
        </>
      }
    />
  );
}
