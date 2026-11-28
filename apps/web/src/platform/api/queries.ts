import { useQuery } from "@tanstack/react-query";
import { api, call, type Schemas } from "@/platform/api/client";
import { rememberEmail } from "@/platform/navigation";

export type Me = Schemas["MeOut"];
export type Options = Schemas["OptionsOut"];
export type Settings = Schemas["SettingsOut"];
export type Teacher = Schemas["TeacherOut"];

export const queryKeys = {
  me: ["me"],
  options: ["options"],
  teachers: ["teachers"],
} as const;

export async function fetchMe(): Promise<Me> {
  const me = await call(api.GET("/api/me"));
  rememberEmail(me.email);
  return me;
}

export function useMe() {
  return useQuery({ queryKey: queryKeys.me, queryFn: fetchMe, retry: false, refetchOnWindowFocus: true });
}

export function useOptions() {
  return useQuery({
    queryKey: queryKeys.options,
    queryFn: () => call(api.GET("/api/meta/options")),
    staleTime: Infinity,
  });
}

export function useTeachers() {
  return useQuery({ queryKey: queryKeys.teachers, queryFn: () => call(api.GET("/api/me/teachers")) });
}
