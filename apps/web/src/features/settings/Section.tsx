import type { ReactNode } from "react";
import { LiveRegion } from "@/components/Status/Status";
import { t, type CopyKey } from "@/platform/copy";
import type { SectionId, SectionStatus } from "@/features/settings/useSettingsSave";
import styles from "./settings.module.css";

export function Section({
  id,
  title,
  hint,
  status,
  children,
}: {
  id: SectionId;
  title: CopyKey;
  hint?: CopyKey;
  status: SectionStatus;
  children: ReactNode;
}) {
  const own = status?.section === id ? status : null;
  return (
    <section aria-labelledby={`${id}-title`} className={styles.section}>
      <h2 id={`${id}-title`} tabIndex={-1} className={styles.sectionTitle}>
        {t(title)}
      </h2>
      {hint && <p className={styles.sectionHint}>{t(hint)}</p>}
      <div className={styles.rows}>{children}</div>
      <LiveRegion tone={own?.tone ?? "success"} className={styles.status}>
        {own?.text ?? ""}
      </LiveRegion>
    </section>
  );
}
