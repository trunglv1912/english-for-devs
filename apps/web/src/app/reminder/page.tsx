import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { ReminderPage } from "@/features/reminder/ReminderView";

export const metadata: Metadata = { title: t("common.title.reminder") };

export default function ReminderRoute() {
  return <ReminderPage />;
}
