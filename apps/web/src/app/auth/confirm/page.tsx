import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { ConfirmPage } from "@/features/auth/ConfirmView";

export const metadata: Metadata = { title: t("common.title.confirm") };

export default function ConfirmRoute() {
  return <ConfirmPage />;
}
