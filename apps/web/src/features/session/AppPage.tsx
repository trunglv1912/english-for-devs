"use client";

import type { ReactNode } from "react";
import { AppShell, type Section } from "@/components/AppShell/AppShell";
import type { Me } from "@/platform/api/queries";
import { DeletionBanner } from "@/features/deletion/DeletionBanner";
import { SessionGate } from "@/features/session/SessionGate";

export function AppPage({ section, children }: { section: Section; children: (me: Me) => ReactNode }) {
  return (
    <SessionGate page="app">
      {(me) => (
        <AppShell current={section} banner={<DeletionBanner me={me} />}>
          {children(me)}
        </AppShell>
      )}
    </SessionGate>
  );
}
