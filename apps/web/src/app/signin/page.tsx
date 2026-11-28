import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { SignInPage } from "@/features/auth/SignInView";

export const metadata: Metadata = { title: t("common.title.signIn") };

export default function SignInRoute() {
  return <SignInPage />;
}
