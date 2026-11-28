import { signInPath } from "@/platform/api/client";
import { useMe } from "@/platform/api/queries";
import { useAppearance, useRedirect } from "@/platform/effects";
import { guardTarget, sessionState, type PageKind } from "@/features/session/guard";

export function useSession(page: PageKind, hold = false) {
  const me = useMe();
  const state = sessionState(me.isPending || (me.isFetching && me.isError), me.error, me.data);
  const target = hold ? null : guardTarget(page, state);
  useRedirect(target === "/signin/" ? signInPath() : target);
  useAppearance(me.data?.settings.appearance);
  return { me, state, redirecting: target !== null };
}
