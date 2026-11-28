import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/Button/Button";
import { LiveRegion } from "@/components/Status/Status";
import { api, call } from "@/platform/api/client";
import { queryKeys, type Me } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { shortDate } from "@/platform/format";
import styles from "./deletion.module.css";

export function DeletionBanner({ me }: { me: Me }) {
  const queryClient = useQueryClient();
  const keep = useMutation({
    mutationFn: () => call(api.DELETE("/api/me/deletion")),
    onSuccess: () => queryClient.setQueryData<Me>(queryKeys.me, (current) => (current ? { ...current, deletion: null } : current)),
  });
  const status = keep.isSuccess ? t("settings.deletionBanner.kept") : keep.isError ? t("common.saveError") : "";

  return (
    <>
      {me.deletion && (
        <section className={styles.banner} aria-labelledby="deletion-title">
          <h2 id="deletion-title" className={styles.title}>
            {t("settings.deletionBanner.title", { date: shortDate(me.deletion.due_at) })}
          </h2>
          <p className={styles.body}>{t("settings.deletionBanner.body")}</p>
          <span>
            <Button variant="secondary" size="medium" disabled={keep.isPending} onClick={() => keep.mutate()}>
              {t("settings.deletionBanner.keep")}
            </Button>
          </span>
        </section>
      )}
      <LiveRegion tone={keep.isError ? "error" : "success"} className={styles.status}>
        {status}
      </LiveRegion>
    </>
  );
}
