import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, call, type Schemas } from "@/platform/api/client";
import { rememberEmail } from "@/platform/navigation";

export type Me = Schemas["MeOut"];
export type Options = Schemas["OptionsOut"];
export type Settings = Schemas["SettingsOut"];
export type Teacher = Schemas["TeacherOut"];
export type Today = Schemas["TodayOut"];
export type StudySession = Schemas["SessionOut"];
export type WarmUp = Schemas["WarmUpOut"];
export type ReviewCard = Schemas["Card"];
export type Rating = Schemas["ReviewIn"]["rating"];
export type Review = Schemas["ReviewIn"];

export const queryKeys = {
  me: ["me"],
  options: ["options"],
  teachers: ["teachers"],
  study: ["study"],
  today: ["study", "today"],
  warmUp: (id: string) => ["study", "warmUp", id],
} as const;

export async function fetchMe(): Promise<Me> {
  const me = await call(api.GET("/api/me"));
  rememberEmail(me.email);
  return me;
}

export function useMe() {
  return useQuery({ queryKey: queryKeys.me, queryFn: fetchMe, retry: false, refetchOnWindowFocus: true });
}

export function useSaveTimezone() {
  const queryClient = useQueryClient();
  return useMutation({
    scope: { id: "settings" },
    mutationFn: (timezone: string) => call(api.PATCH("/api/me/settings", { body: { timezone } })),
    onSuccess: (settings) => queryClient.setQueryData<Me>(queryKeys.me, (me) => (me ? { ...me, settings: { ...me.settings, timezone: settings.timezone } } : me)),
  });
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

export function useToday() {
  return useQuery({ queryKey: queryKeys.today, queryFn: () => call(api.GET("/api/study/today")), refetchOnWindowFocus: true });
}

const studyMutation = { scope: { id: "study" }, networkMode: "always" } as const;

export function useStartSession() {
  const queryClient = useQueryClient();
  return useMutation({
    ...studyMutation,
    mutationFn: (restart: boolean) => call(api.POST("/api/study/sessions", { body: { restart } })),
    onSuccess: (session) => queryClient.setQueryData<Today>(queryKeys.today, (today) => today && { ...today, active: session }),
  });
}

export function useWarmUp(sessionId: string) {
  return useQuery({
    queryKey: queryKeys.warmUp(sessionId),
    queryFn: () => call(api.GET("/api/study/sessions/{session_id}/warm-up", { params: { path: { session_id: sessionId } } })),
  });
}

export function useReview(sessionId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    ...studyMutation,
    mutationFn: (review: Review) =>
      call(api.POST("/api/study/sessions/{session_id}/warm-up/reviews", { params: { path: { session_id: sessionId } }, body: review })),
    onSuccess: (warmUp) => queryClient.setQueryData(queryKeys.warmUp(sessionId), warmUp),
  });
}

export function useCompleteStep() {
  const queryClient = useQueryClient();
  return useMutation({
    ...studyMutation,
    mutationFn: ({ sessionId, position }: { sessionId: string; position: number }) =>
      call(api.POST("/api/study/sessions/{session_id}/steps/{position}/complete", { params: { path: { session_id: sessionId, position } } })),
    onSuccess: async (session) => {
      queryClient.setQueryData<Today>(
        queryKeys.today,
        (today) => today && (session.status === "finished" ? { ...today, active: null, finished: session } : { ...today, active: session }),
      );
      await queryClient.invalidateQueries({ queryKey: queryKeys.today });
    },
  });
}
