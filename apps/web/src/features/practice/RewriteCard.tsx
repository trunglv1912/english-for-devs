import { useId } from "react";
import { t } from "@/platform/copy";
import { inputClass, type CardProps } from "@/features/practice/cards";
import styles from "./practice.module.css";

export function RewriteCard({ item, value, answer, onChange }: CardProps) {
  const id = useId();
  const shared = {
    id,
    value,
    readOnly: answer !== null,
    autoCapitalize: "off",
    spellCheck: false,
    maxLength: 300,
    "aria-invalid": answer?.outcome === "wrong" ? true : undefined,
    className: inputClass(answer),
  } as const;
  return (
    <div className={styles.field}>
      {item.source && <p className={styles.source}>{item.source}</p>}
      <label htmlFor={id} className={styles.fieldLabel}>
        {item.audience ? t("practice.card.message", { audience: t(`practice.card.audience.${item.audience}`) }) : t("practice.card.rewrite")}
      </label>
      {item.audience ? (
        <textarea rows={3} {...shared} onChange={(event) => onChange(event.target.value)} />
      ) : (
        <input
          type="text"
          autoComplete="off"
          placeholder={t("practice.card.rewritePlaceholder")}
          {...shared}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
    </div>
  );
}
