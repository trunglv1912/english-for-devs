import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError, call, type Schemas } from "@/platform/api/client";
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

function useStudyErrors() {
  const queryClient = useQueryClient();
  return (error: unknown, refresh: readonly string[] = queryKeys.study) => {
    if (!(error instanceof ApiError)) return;
    if (error.code === "onboarding_required") void queryClient.invalidateQueries({ queryKey: queryKeys.me });
    if (error.status === 409) void queryClient.invalidateQueries({ queryKey: refresh });
  };
}

function rethrowing<T>(request: Promise<T>, handle: (error: unknown) => void): Promise<T> {
  return request.catch((error: unknown) => {
    handle(error);
    throw error;
  });
}

export function useToday() {
  const handle = useStudyErrors();
  return useQuery({
    queryKey: queryKeys.today,
    queryFn: () => rethrowing(call(api.GET("/api/study/today")), handle),
    refetchOnWindowFocus: true,
  });
}

function useSetToday() {
  const queryClient = useQueryClient();
  return (update: (today: Today) => Today) => queryClient.setQueryData<Today>(queryKeys.today, (today) => (today ? update(today) : today));
}

export function useStartSession() {
  const setToday = useSetToday();
  const handle = useStudyErrors();
  return useMutation({
    scope: { id: "study" },
    mutationFn: (restart: boolean) => call(api.POST("/api/study/sessions", { body: { restart } })),
    onSuccess: (session) => setToday((today) => ({ ...today, active: session })),
    onError: (error) => handle(error),
  });
}

export function useWarmUp(sessionId: string) {
  const handle = useStudyErrors();
  return useQuery({
    queryKey: queryKeys.warmUp(sessionId),
    queryFn: () =>
      rethrowing(
        call(api.GET("/api/study/sessions/{session_id}/warm-up", { params: { path: { session_id: sessionId } } })),
        (error) => handle(error, queryKeys.today),
      ),
  });
}

export function useReview(sessionId: string) {
  const queryClient = useQueryClient();
  const handle = useStudyErrors();
  return useMutation({
    scope: { id: "study" },
    mutationFn: (review: Review) =>
      call(api.POST("/api/study/sessions/{session_id}/warm-up/reviews", { params: { path: { session_id: sessionId } }, body: review })),
    onSuccess: (warmUp) => queryClient.setQueryData(queryKeys.warmUp(sessionId), warmUp),
    onError: (error) => handle(error),
  });
}

export function useCompleteStep() {
  const queryClient = useQueryClient();
  const setToday = useSetToday();
  const handle = useStudyErrors();
  return useMutation({
    scope: { id: "study" },
    mutationFn: ({ sessionId, position }: { sessionId: string; position: number }) =>
      call(api.POST("/api/study/sessions/{session_id}/steps/{position}/complete", { params: { path: { session_id: sessionId, position } } })),
    onSuccess: (session) => {
      setToday((today) => (session.status === "finished" ? { ...today, active: null, finished: session } : { ...today, active: session }));
      void queryClient.invalidateQueries({ queryKey: queryKeys.today });
    },
    onError: (error) => handle(error),
  });
}
