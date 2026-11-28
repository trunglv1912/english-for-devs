import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { DeleteConfirmPage } from "@/features/deletion/DeleteConfirmView";

export const metadata: Metadata = { title: t("common.title.deleteAccount") };

export default function DeleteAccountRoute() {
  return <DeleteConfirmPage />;
}
