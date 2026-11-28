import type { Metadata } from "next";
import { ButtonLink } from "@/components/Button/Button";
import { MessagePage } from "@/components/Page/Page";
import { t } from "@/platform/copy";

export const metadata: Metadata = { title: t("common.title.notFound") };

export default function NotFound() {
  return <MessagePage title={t("common.notFound.title")} body={t("common.notFound.body")} actions={<ButtonLink href="/">{t("common.goHome")}</ButtonLink>} />;
}
