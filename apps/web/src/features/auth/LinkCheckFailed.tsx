import { Button, ButtonLink } from "@/components/Button/Button";
import { Notice } from "@/components/Status/Status";
import { t, type CopyKey } from "@/platform/copy";
import styles from "./auth.module.css";

export function LinkCheckFailed({ message, onRetry }: { message: CopyKey; onRetry: () => void }) {
  return (
    <Notice
      title={t(message)}
      body={t("common.loadError.body")}
      action={
        <span className={styles.actions}>
          <Button variant="secondary" size="medium" onClick={onRetry}>
            {t("common.retry")}
          </Button>
          <ButtonLink href="/signin/" variant="tertiary" size="medium">
            {t("auth.expired.backToSignIn")}
          </ButtonLink>
        </span>
      }
    />
  );
}
