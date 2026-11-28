import { useState } from "react";
import { Button } from "@/components/Button/Button";
import { LiveRegion } from "@/components/Status/Status";
import { t, tRich } from "@/platform/copy";
import { useCountdown, useFocusOnChange } from "@/platform/effects";
import { useSendLink } from "@/features/auth/useSendLink";
import styles from "./auth.module.css";

export const RESEND_AFTER_SECONDS = 30;

type SentViewProps = { email: string; onChangeEmail?: () => void };

export function SentView({ email, onChangeEmail }: SentViewProps) {
  const [sends, setSends] = useState(0);
  const left = useCountdown(RESEND_AFTER_SECONDS, sends);
  const resend = useSendLink();
  const headingRef = useFocusOnChange<HTMLHeadingElement>(email);
  const status = resend.isError ? t("auth.signIn.networkError") : resend.isSuccess && sends > 0 ? t("auth.sent.resent") : "";

  return (
    <div className={styles.stack}>
      <h1 ref={headingRef} tabIndex={-1} className={styles.title}>
        {t("auth.sent.title")}
      </h1>
      <p className={styles.secondary}>
        {tRich("auth.sent.linkSentTo", { email: <strong className={styles.email}>{email}</strong> })}
      </p>
      <p className={styles.secondary}>{t("auth.sent.firstTime")}</p>
      {onChangeEmail && (
        <span>
          <Button variant="secondary" size="medium" onClick={onChangeEmail}>
            {t("auth.sent.changeEmail")}
          </Button>
        </span>
      )}
      <p className={styles.muted}>
        {tRich("auth.sent.nothingYet", {
          resend: (
            <Button
              variant="link"
              size="medium"
              disabled={left > 0 || resend.isPending}
              onClick={() => resend.mutate(email, { onSuccess: () => setSends((count) => count + 1) })}
            >
              {left > 0 ? t("auth.sent.resendIn", { seconds: left }) : t("auth.sent.resend")}
            </Button>
          ),
        })}
      </p>
      <LiveRegion tone={resend.isError ? "error" : "neutral"}>{status}</LiveRegion>
    </div>
  );
}
