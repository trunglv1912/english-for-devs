"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { SignInView } from "@/features/auth/SignInView";

function SignInRoute() {
  return <SignInView expired={useSearchParams().get("expired") === "1"} />;
}

export default function SignInPage() {
  return (
    <Suspense>
      <SignInRoute />
    </Suspense>
  );
}
