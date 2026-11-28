import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, call, type Schemas } from "@/platform/api/client";
import { queryKeys, type Me } from "@/platform/api/queries";
import { t, type CopyKey, type CopyVars } from "@/platform/copy";

export type SectionId = "language" | "work" | "session" | "teachers" | "privacy" | "account";
export type SectionStatus = { section: SectionId; text: string; tone: "success" | "error" } | null;
export type Say = (section: SectionId, key: CopyKey, tone?: "success" | "error", vars?: CopyVars) => void;
type Settings = Me["settings"];
type Patch = Partial<Settings> & Schemas["SettingsUpdate"];
type Save = { section: SectionId; patch: Patch; previous: Partial<Settings> };

export function useStatus(): { status: SectionStatus; say: Say; clear: (section: SectionId) => void } {
  const [status, setStatus] = useState<SectionStatus>(null);
  const say: Say = (section, key, tone = "success", vars = {}) => setStatus({ section, text: t(key, vars), tone });
  const clear = (section: SectionId) => setStatus((current) => (current?.section === section ? null : current));
  return { status, say, clear };
}

function pick(settings: Settings, patch: Patch): Partial<Settings> {
  return Object.fromEntries(Object.keys(patch).map((key) => [key, settings[key as keyof Settings]]));
}

export function useSettingsSave(say: Say) {
  const queryClient = useQueryClient();
  const merge = (values: Partial<Settings>) =>
    queryClient.setQueryData<Me>(queryKeys.me, (me) => (me ? { ...me, settings: { ...me.settings, ...values } } : me));

  const mutation = useMutation({
    scope: { id: "settings" },
    mutationFn: ({ patch }: Save) => call(api.PATCH("/api/me/settings", { body: patch })),
    onSuccess: (saved, { section, patch }) => {
      merge(pick(saved, patch));
      say(section, section === "work" ? "settings.work.saved" : "common.saved");
    },
    onError: (_error, { section, previous }) => {
      merge(previous);
      say(section, "common.saveError", "error");
    },
  });

  return (section: SectionId, patch: Patch) => {
    const me = queryClient.getQueryData<Me>(queryKeys.me);
    void queryClient.cancelQueries({ queryKey: queryKeys.me });
    merge(patch);
    mutation.mutate({ section, patch, previous: me ? pick(me.settings, patch) : {} });
  };
}
