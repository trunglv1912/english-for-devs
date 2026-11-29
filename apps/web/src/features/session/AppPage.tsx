"use client";

import type { ReactNode } from "react";
import { AppShell, type Section } from "@/components/AppShell/AppShell";
import type { Me } from "@/platform/api/queries";
import { DeletionBanner } from "@/features/deletion/DeletionBanner";
import { SessionGate } from "@/features/session/SessionGate";

type AppPageProps = { section: Section; aside?: ReactNode; wide?: boolean; children: (me: Me) => ReactNode };

export function AppPage({ section, aside, wide, children }: AppPageProps) {
  return (
    <SessionGate page="app">
      {(me) => (
        <AppShell current={section} aside={aside} wide={wide} banner={<DeletionBanner me={me} />}>
          {children(me)}
        </AppShell>
      )}
    </SessionGate>
  );
}
