import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { SessionView } from "@/features/study/SessionView";

export const metadata: Metadata = { title: t("common.title.session") };

export default function SessionPage() {
  return <SessionView />;
}
