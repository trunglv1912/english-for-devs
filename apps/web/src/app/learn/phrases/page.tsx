import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { PhrasesView } from "@/features/phrases/PhrasesView";

export const metadata: Metadata = { title: t("common.title.phrases") };

export default function PhrasesPage() {
  return <PhrasesView />;
}
