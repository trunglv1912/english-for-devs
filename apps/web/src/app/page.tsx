"use client";

import { SessionGate } from "@/features/session/SessionGate";

export default function RootPage() {
  return <SessionGate page="root">{() => null}</SessionGate>;
}
