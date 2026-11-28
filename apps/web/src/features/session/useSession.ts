import { useMe, useSaveTimezone } from "@/platform/api/queries";
import { useAppearance, useRedirect, useTimezoneSync } from "@/platform/effects";
import { returnTarget, signInPath } from "@/platform/navigation";
import { guardTarget, sessionState, type PageKind } from "@/features/session/guard";

export function useSession(page: PageKind) {
  const me = useMe();
  const state = sessionState(me.isPending || (me.isFetching && me.isError), me.error, me.data);
  const guarded = guardTarget(page, state);
  const target = page === "root" && guarded ? returnTarget(guarded) : guarded;
  useRedirect(target === "/signin/" ? signInPath() : target);
  useAppearance(me.data?.settings.appearance);
  const saveTimezone = useSaveTimezone();
  useTimezoneSync(me.data?.settings.timezone, saveTimezone.mutate);
  return { me, state, redirecting: target !== null };
}
