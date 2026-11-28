import { useMutation } from "@tanstack/react-query";
import { Button } from "@/components/Button/Button";
import { api, call } from "@/platform/api/client";
import type { Me } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { leaveToSignIn } from "@/platform/navigation";
import { Section } from "@/features/settings/Section";
import type { SectionStatus, useStatus } from "@/features/settings/useSettingsSave";
import styles from "./settings.module.css";

type Say = ReturnType<typeof useStatus>["say"];

export function AccountSection({ me, status, say }: { me: Me; status: SectionStatus; say: Say }) {
  const signOut = useMutation({
    mutationFn: (everywhere: boolean) =>
      call(everywhere ? api.POST("/api/auth/sign-out-everywhere") : api.POST("/api/auth/sign-out")),
    onSuccess: leaveToSignIn,
    onError: () => say("account", "settings.account.signOutError", "error"),
  });

  return (
    <Section id="account" title="settings.account.title" status={status}>
      <div className={styles.row}>
        <span className={styles.rowText}>
          <span className={styles.rowStrong}>{me.email}</span>
        </span>
        <Button variant="secondary" size="medium" disabled={signOut.isPending} onClick={() => signOut.mutate(false)}>
          {t("settings.account.signOut")}
        </Button>
      </div>
      <div className={`${styles.row} ${styles.last}`}>
        <span className={styles.rowText}>
          <span className={styles.rowLabel}>{t("settings.account.everywhere")}</span>
          <span className={styles.rowHint}>{t("settings.account.everywhereHint")}</span>
        </span>
        <Button variant="secondary" size="medium" disabled={signOut.isPending} onClick={() => signOut.mutate(true)}>
          {t("settings.account.everywhereButton")}
        </Button>
      </div>
    </Section>
  );
}
