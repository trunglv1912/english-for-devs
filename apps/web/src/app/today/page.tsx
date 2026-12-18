import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { TodayView } from "@/features/today";

export const metadata: Metadata = { title: t("common.title.today") };

export default function TodayPage() {
  return <TodayView />;
}
