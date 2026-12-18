import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { SessionDoneView } from "@/features/study";

export const metadata: Metadata = { title: t("common.title.sessionDone") };

export default function SessionDonePage() {
  return <SessionDoneView />;
}
