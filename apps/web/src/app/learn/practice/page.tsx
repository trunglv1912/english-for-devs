import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { PracticeView } from "@/features/practice/PracticeView";

export const metadata: Metadata = { title: t("common.title.practice") };

export default function PracticePage() {
  return <PracticeView />;
}
