import { SubNav } from "@/components/SubNav/SubNav";
import { t } from "@/platform/copy";

export type LearnSection = "tenses" | "phrases";

export function LearnNav({ current }: { current: LearnSection }) {
  return (
    <SubNav
      label={t("common.nav.learnLabel")}
      items={[
        { key: "tenses", label: t("common.nav.tenses"), href: "/learn/tenses/" },
        { key: "phrases", label: t("common.nav.phrases"), href: "/learn/phrases/" },
      ]}
      current={current}
    />
  );
}
