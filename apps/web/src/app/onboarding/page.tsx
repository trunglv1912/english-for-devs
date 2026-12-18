import type { Metadata } from "next";
import { t } from "@/platform/copy";
import { OnboardingView } from "@/features/onboarding";

export const metadata: Metadata = { title: t("common.title.onboarding") };

export default function OnboardingPage() {
  return <OnboardingView />;
}
