import { useMutation, useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query";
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
export type TensePath = Schemas["PathOut"];
export type TenseUnit = Schemas["TenseUnitOut"];
export type Lesson = Schemas["Lesson"];
export type AckStep = Schemas["AckStep"];
export type PracticeRun = Schemas["RunOut"];
export type PracticeItem = Schemas["PracticeItem"];
export type PracticeAnswer = Schemas["PracticeAnswer"];
export type Answer = Schemas["AnswerIn"];
export type PlanStep = Today["plan"]["steps"][number];
export type StudyStep = StudySession["steps"][number];
export type Summary = NonNullable<StudySession["summary"]>;
export type PracticeSets = Schemas["PracticeSetsOut"];
export type PracticeSet = Schemas["PracticeSetOut"];
export type StartSession = Schemas["StartIn"];
export type SessionKind = NonNullable<StartSession["kind"]>;
export type WelcomeBack = Schemas["WelcomeBack"];
export type ReminderLink = Schemas["ReminderLinkOut"];
export type PhraseLibrary = Schemas["LibraryOut"];
export type LibraryWord = Schemas["LibraryWord"];
export type ReviewQueue = Schemas["ReviewQueueOut"];
export type PausedCard = Schemas["PausedCard"];

export const queryKeys = {
  me: ["me"],
  options: ["options"],
  teachers: ["teachers"],
  study: ["study"],
  today: ["study", "today"],
  warmUp: (id: string) => ["study", "warmUp", id],
  tenses: ["tenses"],
  tensePath: ["tenses", "path"],
  tenseUnit: (id: string) => ["tenses", "unit", id],
  practice: ["practice"],
  practiceRun: (id: string) => ["practice", "run", id],
  practiceSets: ["practice", "sets"],
  reminderLink: ["reminderLink"],
  phrases: ["phrases"],
  phraseLibrary: ["phrases", "library"],
  phraseReviews: ["phrases", "review"],
  phraseReview: (topic: string | null) => ["phrases", "review", topic ?? ""],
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
    mutationFn: (start: StartSession) => call(api.POST("/api/study/sessions", { body: start })),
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

export function useTensePath() {
  return useQuery({ queryKey: queryKeys.tensePath, queryFn: () => call(api.GET("/api/tenses/path")) });
}

export function useTenseUnit(unitId: string | null) {
  return useQuery({
    queryKey: queryKeys.tenseUnit(unitId ?? ""),
    queryFn: () => call(api.GET("/api/tenses/units/{unit_id}", { params: { path: { unit_id: unitId ?? "" } } })),
    enabled: unitId !== null,
  });
}

async function refreshProgress(queryClient: QueryClient): Promise<void> {
  await Promise.all([queryClient.invalidateQueries({ queryKey: queryKeys.tensePath }), queryClient.invalidateQueries({ queryKey: queryKeys.today })]);
}

const tensesMutation = { scope: { id: "tenses" }, networkMode: "always" } as const;

export function useCompleteTenseStep(unitId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    ...tensesMutation,
    mutationFn: (step: AckStep) => call(api.POST("/api/tenses/units/{unit_id}/steps/{n}/complete", { params: { path: { unit_id: unitId, n: step } } })),
    onSuccess: async (unit) => {
      queryClient.setQueryData(queryKeys.tenseUnit(unitId), unit);
      await refreshProgress(queryClient);
    },
  });
}

export function useStartTensePractice(unitId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    ...tensesMutation,
    mutationFn: () => call(api.POST("/api/tenses/units/{unit_id}/practice", { params: { path: { unit_id: unitId } } })),
    onSuccess: (run) => queryClient.setQueryData(queryKeys.practiceRun(run.id), run),
  });
}

export function usePracticeRun(run: PracticeRun | null) {
  const runId = run?.id ?? "";
  return useQuery({
    queryKey: queryKeys.practiceRun(runId),
    queryFn: () => call(api.GET("/api/practice/runs/{run_id}", { params: { path: { run_id: runId } } })),
    initialData: run ?? undefined,
    enabled: run !== null,
    staleTime: Infinity,
  });
}

const practiceMutation = { scope: { id: "practice" }, networkMode: "always" } as const;

type Answered = { answer: PracticeAnswer; run: PracticeRun };

function useSaveRun(onAnswered: (answered: Answered) => void) {
  const queryClient = useQueryClient();
  return async (answered: Answered) => {
    const { run } = answered;
    onAnswered(answered);
    queryClient.setQueryData(queryKeys.practiceRun(run.id), run);
    if (run.status === "active") return;
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: queryKeys.tenses }),
      queryClient.invalidateQueries({ queryKey: queryKeys.study }),
      queryClient.invalidateQueries({ queryKey: queryKeys.practiceSets }),
    ]);
  };
}

export function useAnswer(runId: string, onAnswered: (answered: Answered) => void) {
  const saveRun = useSaveRun(onAnswered);
  return useMutation({
    ...practiceMutation,
    mutationFn: (answer: Answer) => call(api.POST("/api/practice/runs/{run_id}/answers", { params: { path: { run_id: runId } }, body: answer })),
    onSuccess: saveRun,
  });
}

export function useSelfCheck(runId: string, onAnswered: (answered: Answered) => void) {
  const saveRun = useSaveRun(onAnswered);
  return useMutation({
    ...practiceMutation,
    mutationFn: ({ answerId, right }: { answerId: string; right: boolean }) =>
      call(api.POST("/api/practice/runs/{run_id}/answers/{answer_id}/self-check", { params: { path: { run_id: runId, answer_id: answerId } }, body: { right } })),
    onSuccess: saveRun,
  });
}

export function usePracticeSets() {
  return useQuery({ queryKey: queryKeys.practiceSets, queryFn: () => call(api.GET("/api/practice/sets")) });
}

const startMutation = { scope: { id: "started" }, networkMode: "always" } as const;

export function useStartSet(setId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    ...startMutation,
    mutationFn: () => call(api.POST("/api/practice/sets/{set_id}/runs", { params: { path: { set_id: setId } } })),
    onSuccess: (run) => {
      queryClient.setQueryData(queryKeys.practiceRun(run.id), run);
      void queryClient.invalidateQueries({ queryKey: queryKeys.practiceSets });
    },
  });
}

export function useStartSessionPractice(sessionId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    ...startMutation,
    mutationFn: () => call(api.POST("/api/study/sessions/{session_id}/practice", { params: { path: { session_id: sessionId } } })),
    onSuccess: (run) => queryClient.setQueryData(queryKeys.practiceRun(run.id), run),
  });
}

function withRun(set: PracticeSet, run: PracticeRun): PracticeSet {
  if (set.id !== run.ref) return set;
  return { ...set, run: run.status === "active" ? { id: run.id, position: run.position, total: run.total } : null };
}

export function useShowRunInSets(): (run: PracticeRun) => void {
  const queryClient = useQueryClient();
  return (run) => {
    if (run.kind !== "set") return;
    queryClient.setQueryData<PracticeSets>(queryKeys.practiceSets, (sets) =>
      sets ? { missed: withRun(sets.missed, run), sets: sets.sets.map((set) => withRun(set, run)) } : sets,
    );
  };
}

export function usePhraseLibrary() {
  return useQuery({ queryKey: queryKeys.phraseLibrary, queryFn: () => call(api.GET("/api/phrases/library")) });
}

const topicQuery = (topic: string | null) => ({ query: topic === null ? {} : { topic } });

export function usePhraseReview(topic: string | null) {
  return useQuery({ queryKey: queryKeys.phraseReview(topic), queryFn: () => call(api.GET("/api/phrases/review", { params: topicQuery(topic) })) });
}

async function refreshPhrases(queryClient: QueryClient, kept: readonly string[]): Promise<void> {
  const others = (keys: readonly unknown[]) => keys.join("/") !== kept.join("/");
  await Promise.all(
    [queryKeys.phraseLibrary, queryKeys.phraseReviews, queryKeys.study].map((queryKey) =>
      queryClient.invalidateQueries({ queryKey, predicate: (query) => others(query.queryKey) }),
    ),
  );
}

const phrasesMutation = { scope: { id: "phrases" }, networkMode: "always" } as const;

export function useRatePhrase() {
  const queryClient = useQueryClient();
  return useMutation({
    ...phrasesMutation,
    mutationFn: ({ review, topic }: { review: Review; topic: string | null }) =>
      call(api.POST("/api/phrases/review/ratings", { params: topicQuery(topic), body: review })),
    onSuccess: (queue, { topic }) => {
      queryClient.setQueryData(queryKeys.phraseReview(topic), queue);
      void refreshPhrases(queryClient, queryKeys.phraseReview(topic));
    },
  });
}

export function useResumePhrase() {
  const queryClient = useQueryClient();
  return useMutation({
    ...phrasesMutation,
    mutationFn: (cardId: string) => call(api.POST("/api/phrases/cards/{card_id}/resume", { params: { path: { card_id: cardId } } })),
    onSuccess: (word) => {
      queryClient.setQueryData<PhraseLibrary>(
        queryKeys.phraseLibrary,
        (library) => library && { ...library, words: library.words.map((each) => (each.item_id === word.item_id ? word : each)) },
      );
      void refreshPhrases(queryClient, []);
    },
  });
}

export function useReminderLink(token: string) {
  return useQuery({
    queryKey: queryKeys.reminderLink,
    queryFn: () => call(api.POST("/api/account/reminder-link/read", { body: { token } })),
    enabled: token !== "",
    staleTime: Infinity,
    retry: false,
    refetchOnReconnect: false,
    refetchOnWindowFocus: false,
  });
}

export function useChangeReminder(token: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (reminderTime: string | null) => call(api.POST("/api/account/reminder-link/change", { body: { token, reminder_time: reminderTime } })),
    onSuccess: (link) => queryClient.setQueryData(queryKeys.reminderLink, link),
  });
}
