import { SubNav } from "@/components/SubNav/SubNav";
import { t } from "@/platform/copy";

export type LearnSection = "tenses" | "practice";

export function LearnNav({ current }: { current: LearnSection }) {
  return (
    <SubNav
      label={t("common.nav.learnLabel")}
      items={[
        { key: "tenses", label: t("common.nav.tenses"), href: "/learn/tenses/" },
        { key: "practice", label: t("common.nav.practice"), href: "/learn/practice/" },
      ]}
      current={current}
    />
  );
}
