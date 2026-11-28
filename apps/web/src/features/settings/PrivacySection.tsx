import { useMutation } from "@tanstack/react-query";
import { Button } from "@/components/Button/Button";
import { Dialog } from "@/components/Dialog/Dialog";
import { Switch } from "@/components/Switch/Switch";
import { api, call } from "@/platform/api/client";
import { t } from "@/platform/copy";
import { useDialog } from "@/platform/dialog";
import { saveJson } from "@/platform/download";
import { useSingleFlight } from "@/platform/query";
import { Section } from "@/features/settings/Section";
import type { Say, SectionStatus } from "@/features/settings/useSettingsSave";
import styles from "./settings.module.css";


async function downloadExport(): Promise<void> {
  const data = await call(api.GET("/api/me/export"));
  saveJson(`my-data-${data.exported_at.slice(0, 10)}.json`, data);
}

type PrivacyProps = { keepOriginal: boolean; status: SectionStatus; say: Say; onKeepOriginal: (keep: boolean) => void };

export function PrivacySection({ keepOriginal, status, say, onKeepOriginal }: PrivacyProps) {
  const dialog = useDialog();
  const once = useSingleFlight();
  const download = useMutation({
    mutationFn: downloadExport,
    onSuccess: () => say("privacy", "settings.privacy.downloaded"),
    onError: () => say("privacy", "common.saveError", "error"),
  });
  const requestDeletion = useMutation({
    mutationFn: () => call(api.POST("/api/me/deletion")),
    onSuccess: () => {
      dialog.close();
      say("privacy", "settings.privacy.deleteSent");
    },
    onError: () => {
      dialog.close();
      say("privacy", "common.saveError", "error");
    },
  });

  return (
    <Section id="privacy" title="settings.privacy.title" status={status}>
      <Switch
        label={t("settings.privacy.keepOriginal")}
        hint={t(keepOriginal ? "settings.privacy.keepOriginalHintOn" : "settings.privacy.keepOriginalHint")}
        checked={keepOriginal}
        onChange={onKeepOriginal}
      />
      <div className={styles.row}>
        <span className={styles.rowText}>
          <span className={styles.rowLabel}>{t("settings.privacy.download")}</span>
          <span className={styles.rowHint}>{t("settings.privacy.downloadHint")}</span>
        </span>
        <Button variant="secondary" size="medium" disabled={download.isPending} onClick={() => download.mutate()}>
          {t("settings.privacy.downloadButton")}
        </Button>
      </div>
      <div className={`${styles.row} ${styles.last}`}>
        <span className={styles.rowText}>
          <span className={`${styles.rowLabel} ${styles.danger}`}>{t("settings.privacy.delete")}</span>
          <span className={styles.rowHint}>{t("settings.privacy.deleteHint")}</span>
        </span>
        <Button variant="danger" size="medium" onClick={dialog.open}>
          {t("settings.privacy.deleteButton")}
        </Button>
      </div>
      <Dialog
        dialogRef={dialog.ref}
        title={t("settings.deleteDialog.title")}
        body={t("settings.deleteDialog.body")}
        actions={
          <>
            <Button variant="secondary" size="medium" onClick={dialog.close}>
              {t("common.cancel")}
            </Button>
            <Button variant="danger" size="medium" disabled={requestDeletion.isPending} onClick={() => once(() => requestDeletion.mutateAsync())}>
              {t("settings.deleteDialog.confirm")}
            </Button>
          </>
        }
      />
    </Section>
  );
}
