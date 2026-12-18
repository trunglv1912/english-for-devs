"use client";

import { SessionGate } from "@/features/shell";

export default function RootPage() {
  return <SessionGate page="root">{() => null}</SessionGate>;
}
