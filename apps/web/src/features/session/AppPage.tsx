"use client";

import type { ReactNode } from "react";
import { AppShell, type Section } from "@/components/AppShell/AppShell";
import type { Me } from "@/platform/api/queries";
import { DeletionBanner } from "@/features/deletion/DeletionBanner";
import { SessionGate } from "@/features/session/SessionGate";

export function AppPage({ section, aside, children }: { section: Section; aside?: ReactNode; children: (me: Me) => ReactNode }) {
  return (
    <SessionGate page="app">
      {(me) => (
        <AppShell current={section} aside={aside} banner={<DeletionBanner me={me} />}>
          {children(me)}
        </AppShell>
      )}
    </SessionGate>
  );
}
