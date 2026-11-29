import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { TensesView } from "@/features/tenses/TensesView";

export const metadata: Metadata = { title: t("common.title.tenses") };

export default function TensesPage() {
  return <TensesView />;
}
