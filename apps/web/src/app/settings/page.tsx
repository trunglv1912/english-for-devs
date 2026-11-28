import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { SettingsView } from "@/features/settings/SettingsView";

export const metadata: Metadata = { title: t("common.title.settings") };

export default function SettingsPage() {
  return <SettingsView />;
}
