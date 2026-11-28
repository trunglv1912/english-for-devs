import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Button } from "@/components/Button/Button";
import { TextField } from "@/components/Field/Field";
import { Loading } from "@/components/Status/Status";
import { api, ApiError, call } from "@/platform/api/client";
import { queryKeys, useTeachers, type Teacher } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { emailProblem } from "@/features/auth/emailTypo";
import { PageError } from "@/features/session/SessionGate";
import { Section } from "@/features/settings/Section";
import type { SectionStatus, useStatus } from "@/features/settings/useSettingsSave";
import styles from "./settings.module.css";

type Say = ReturnType<typeof useStatus>["say"];
type Draft = { name: string; email: string };
const MAX_NAME = 80;

export function teacherProblem(draft: Draft): boolean {
  const name = draft.name.trim();
  return !name || name.length > MAX_NAME || emailProblem(draft.email) !== null;
}

export function TeachersSection({ status, say }: { status: SectionStatus; say: Say }) {
  const teachers = useTeachers();
  const [editing, setEditing] = useState<string | "new" | null>(null);

  return (
    <Section id="teachers" title="settings.teachers.title" status={status}>
      {teachers.isPending && <Loading label={t("common.loading")} />}
      {teachers.isError && <PageError onRetry={() => void teachers.refetch()} />}
      {teachers.data?.length === 0 && editing !== "new" && <p className={styles.rowHint}>{t("settings.teachers.empty")}</p>}
      <ul className={styles.list}>
        {teachers.data?.map((teacher) =>
          editing === teacher.id ? (
            <li key={teacher.id}>
              <TeacherForm teacher={teacher} say={say} onDone={() => setEditing(null)} />
            </li>
          ) : (
            <li key={teacher.id} className={styles.row}>
              <span className={styles.rowText}>
                <span className={styles.rowStrong}>{teacher.name}</span>
                <span className={styles.rowHint}>{teacher.email}</span>
              </span>
              <Button
                variant="secondary"
                size="medium"
                aria-label={t("settings.teachers.editLabel", { name: teacher.name })}
                onClick={() => setEditing(teacher.id)}
              >
                {t("settings.teachers.edit")}
              </Button>
            </li>
          ),
        )}
      </ul>
      {editing === "new" ? (
        <TeacherForm say={say} onDone={() => setEditing(null)} />
      ) : (
        <div className={styles.after}>
          <Button variant="secondary" size="medium" onClick={() => setEditing("new")}>
            {t("settings.teachers.add")}
          </Button>
        </div>
      )}
    </Section>
  );
}

function TeacherForm({ teacher, say, onDone }: { teacher?: Teacher; say: Say; onDone: () => void }) {
  const queryClient = useQueryClient();
  const [draft, setDraft] = useState<Draft>({ name: teacher?.name ?? "", email: teacher?.email ?? "" });
  const [invalid, setInvalid] = useState(false);
  const refresh = () => queryClient.invalidateQueries({ queryKey: queryKeys.teachers });

  const saveTeacher = useMutation({
    mutationFn: (body: Draft) =>
      teacher
        ? call(api.PATCH("/api/me/teachers/{teacher_id}", { params: { path: { teacher_id: teacher.id } }, body }))
        : call(api.POST("/api/me/teachers", { body })),
    onSuccess: async (saved) => {
      await refresh();
      say("teachers", teacher ? "settings.teachers.updated" : "settings.teachers.added", "success", { name: saved.name });
      onDone();
    },
    onError: (error) =>
      say("teachers", error instanceof ApiError && error.status === 409 ? "settings.teachers.exists" : "common.saveError", "error"),
  });

  const remove = useMutation({
    mutationFn: (id: string) => call(api.DELETE("/api/me/teachers/{teacher_id}", { params: { path: { teacher_id: id } } })),
    onSuccess: async () => {
      await refresh();
      say("teachers", "settings.teachers.removed", "success", { name: teacher?.name ?? "" });
      onDone();
    },
    onError: () => say("teachers", "common.saveError", "error"),
  });

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const clean = { name: draft.name.trim(), email: draft.email.trim().toLowerCase() };
    const problem = teacherProblem(clean);
    setInvalid(problem);
    if (!problem) saveTeacher.mutate(clean);
  };

  const busy = saveTeacher.isPending || remove.isPending;
  return (
    <form className={styles.teacherForm} onSubmit={submit} noValidate>
      <TextField
        label={t("settings.teachers.name")}
        autoComplete="off"
        maxLength={MAX_NAME}
        placeholder={t("settings.teachers.namePlaceholder")}
        value={draft.name}
        error={invalid && !draft.name.trim() ? t("settings.teachers.invalid") : null}
        onChange={(event) => setDraft({ ...draft, name: event.target.value })}
      />
      <TextField
        label={t("settings.teachers.email")}
        type="email"
        autoComplete="off"
        placeholder={t("settings.teachers.emailPlaceholder")}
        value={draft.email}
        error={invalid && emailProblem(draft.email) ? t("settings.teachers.invalid") : null}
        onChange={(event) => setDraft({ ...draft, email: event.target.value })}
      />
      <div className={styles.formActions}>
        <Button type="submit" size="medium" disabled={busy}>
          {t("common.save")}
        </Button>
        <Button variant="secondary" size="medium" disabled={busy} onClick={onDone}>
          {t("common.cancel")}
        </Button>
        {teacher && (
          <Button variant="danger" size="medium" disabled={busy} onClick={() => remove.mutate(teacher.id)}>
            {t("settings.teachers.remove")}
          </Button>
        )}
      </div>
    </form>
  );
}
