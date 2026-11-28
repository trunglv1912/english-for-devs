import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, call, type Schemas } from "@/platform/api/client";
import { queryKeys, type Me } from "@/platform/api/queries";
import { t, type CopyKey, type CopyVars } from "@/platform/copy";

export type SectionId = "language" | "work" | "session" | "teachers" | "privacy" | "account";
export type SectionStatus = { section: SectionId; text: string; tone: "success" | "error" } | null;
type Settings = Me["settings"];
type Patch = Partial<Settings> & Schemas["SettingsUpdate"];

export type Say = (section: SectionId, key: CopyKey, tone?: "success" | "error", vars?: CopyVars) => void;

export function useStatus(): { status: SectionStatus; say: Say } {
  const [status, setStatus] = useState<SectionStatus>(null);
  const say: Say = (section, key, tone = "success", vars = {}) =>
    setStatus({ section, text: t(key, vars), tone });
  return { status, say };
}

export function useSettingsSave(initial: Settings, say: Say) {
  const queryClient = useQueryClient();
  const [settings, setSettings] = useState(initial);
  const mutation = useMutation({
    mutationFn: ({ patch }: { section: SectionId; patch: Patch; previous: Settings }) =>
      call(api.PATCH("/api/me/settings", { body: patch })),
    onSuccess: (saved, { section }) => {
      setSettings(saved);
      queryClient.setQueryData<Me>(queryKeys.me, (me) => (me ? { ...me, settings: saved } : me));
      say(section, section === "work" ? "settings.work.saved" : "common.saved");
    },
    onError: (_error, { section, previous }) => {
      setSettings(previous);
      say(section, "common.saveError", "error");
    },
  });

  const save = (section: SectionId, patch: Patch) => {
    setSettings({ ...settings, ...patch });
    mutation.mutate({ section, patch, previous: settings });
  };
  return { settings, save };
}
