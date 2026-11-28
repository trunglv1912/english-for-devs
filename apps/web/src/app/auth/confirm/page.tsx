"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { ConfirmView } from "@/features/auth/ConfirmView";

function ConfirmRoute() {
  return <ConfirmView token={useSearchParams().get("t") ?? ""} />;
}

export default function ConfirmPage() {
  return (
    <Suspense>
      <ConfirmRoute />
    </Suspense>
  );
}
