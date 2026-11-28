import { useState } from "react";
import { useMe, useSaveTimezone } from "@/platform/api/queries";
import { useAppearance, useRedirect, useTimezoneSync } from "@/platform/effects";
import { rememberedReturn, returnTarget, signInPath } from "@/platform/navigation";
import { guardTarget, sessionState, type PageKind } from "@/features/session/guard";

export function useSession(page: PageKind) {
  const me = useMe();
  // WHY: the redirect forgets the stored route before the router leaves, so a re-render must not read it again.
  const [remembered] = useState(rememberedReturn);
  const state = sessionState(me.isPending || (me.isFetching && me.isError), me.error, me.data);
  const guarded = guardTarget(page, state);
  const target = page === "root" && guarded ? returnTarget(guarded, remembered) : guarded;
  useRedirect(target === "/signin/" ? signInPath() : target);
  useAppearance(me.data?.settings.appearance);
  const saveTimezone = useSaveTimezone();
  useTimezoneSync(me.data?.settings.timezone, saveTimezone.mutate);
  return { me, state, redirecting: target !== null };
}
