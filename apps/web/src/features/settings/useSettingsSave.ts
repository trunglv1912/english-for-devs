import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, call, type Schemas } from "@/platform/api/client";
import { queryKeys, type Me } from "@/platform/api/queries";
import { t, type CopyKey } from "@/platform/copy";

export type SectionId = "language" | "work" | "session" | "teachers" | "privacy" | "account";
export type SectionStatus = { section: SectionId; text: string; tone: "success" | "error" } | null;
type Patch = Schemas["SettingsUpdate"];

export function useStatus() {
  const [status, setStatus] = useState<SectionStatus>(null);
  const say = (section: SectionId, key: CopyKey, tone: "success" | "error" = "success", vars = {}) =>
    setStatus({ section, text: t(key, vars), tone });
  return { status, say };
}

export function useSettingsSave(say: ReturnType<typeof useStatus>["say"]) {
  const queryClient = useQueryClient();
  const patchMe = (settings: Partial<Me["settings"]>) =>
    queryClient.setQueryData<Me>(queryKeys.me, (me) => (me ? { ...me, settings: { ...me.settings, ...settings } } : me));

  return useMutation({
    mutationFn: ({ patch }: { section: SectionId; patch: Patch }) => call(api.PATCH("/api/me/settings", { body: patch })),
    onMutate: ({ patch }) => {
      const previous = queryClient.getQueryData<Me>(queryKeys.me)?.settings;
      const defined = Object.fromEntries(Object.entries(patch).filter(([, value]) => value !== undefined));
      patchMe(defined);
      return { previous };
    },
    onSuccess: (settings, { section }) => {
      patchMe(settings);
      say(section, section === "work" ? "settings.work.saved" : "common.saved");
    },
    onError: (_error, { section }, context) => {
      if (context?.previous) patchMe(context.previous);
      say(section, "common.saveError", "error");
    },
  });
}
