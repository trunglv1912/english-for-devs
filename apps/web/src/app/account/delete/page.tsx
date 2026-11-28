"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { DeleteConfirmView } from "@/features/deletion/DeleteConfirmView";

function DeleteRoute() {
  return <DeleteConfirmView token={useSearchParams().get("t") ?? ""} />;
}

export default function DeleteAccountPage() {
  return (
    <Suspense>
      <DeleteRoute />
    </Suspense>
  );
}
