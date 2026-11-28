import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent, type KeyboardEvent } from "react";
import { Button } from "@/components/Button/Button";
import { TextField } from "@/components/Field/Field";
import { Loading } from "@/components/Status/Status";
import { api, ApiError, call } from "@/platform/api/client";
import { queryKeys, useTeachers, type Teacher } from "@/platform/api/queries";
import { t, type CopyKey } from "@/platform/copy";
import { useFocusAfterRender } from "@/platform/effects";
import { emailProblem, MAX_EMAIL } from "@/features/auth/emailTypo";
import { PageError } from "@/features/session/SessionGate";
import { Section } from "@/features/settings/Section";
import type { Say, SectionId, SectionStatus } from "@/features/settings/useSettingsSave";
import styles from "./settings.module.css";

type Draft = { name: string; email: string };
type Closed = "saved" | "cancelled" | "removed";
const MAX_NAME = 80;
const ADD_ID = "teacher-add";
const editId = (teacher: Teacher) => `teacher-edit-${teacher.id}`;

export function teacherProblem(draft: Draft): boolean {
  const name = draft.name.trim();
  return !name || name.length > MAX_NAME || emailProblem(draft.email) !== null;
}

function emailError(email: string): CopyKey | null {
  const problem = emailProblem(email);
  if (!problem) return null;
  return problem === "tooLong" ? "settings.teachers.emailTooLong" : "settings.teachers.invalid";
}

type TeachersProps = { status: SectionStatus; say: Say; clear: (section: SectionId) => void };

export function TeachersSection({ status, say, clear }: TeachersProps) {
  const teachers = useTeachers();
  const [editing, setEditing] = useState<string | "new" | null>(null);
  const focusLater = useFocusAfterRender();

  const open = (target: string | "new") => {
    clear("teachers");
    setEditing(target);
  };
  const close = (teacher: Teacher | undefined, how: Closed) => {
    if (how === "cancelled") clear("teachers");
    focusLater(how === "removed" ? "teachers-title" : teacher ? editId(teacher) : ADD_ID);
    setEditing(null);
  };

  return (
    <Section id="teachers" title="settings.teachers.title" status={status}>
      {teachers.isPending && <Loading label={t("common.loading")} />}
      {teachers.isError && <PageError onRetry={() => void teachers.refetch()} />}
      {teachers.data?.length === 0 && editing !== "new" && <p className={styles.rowHint}>{t("settings.teachers.empty")}</p>}
      <ul className={styles.list}>
        {teachers.data?.map((teacher) =>
          editing === teacher.id ? (
            <li key={teacher.id}>
              <TeacherForm teacher={teacher} say={say} onDone={(how) => close(teacher, how)} />
            </li>
          ) : (
            <li key={teacher.id} className={styles.row}>
              <span className={styles.rowText}>
                <span className={styles.rowStrong}>{teacher.name}</span>
                <span className={styles.rowHint}>{teacher.email}</span>
              </span>
              <Button
                id={editId(teacher)}
                variant="secondary"
                size="medium"
                aria-label={t("settings.teachers.editLabel", { name: teacher.name })}
                onClick={() => open(teacher.id)}
              >
                {t("settings.teachers.edit")}
              </Button>
            </li>
          ),
        )}
      </ul>
      {editing === "new" ? (
        <TeacherForm say={say} onDone={(how) => close(undefined, how)} />
      ) : (
        <div className={styles.after}>
          <Button id={ADD_ID} variant="secondary" size="medium" onClick={() => open("new")}>
            {t("settings.teachers.add")}
          </Button>
        </div>
      )}
    </Section>
  );
}

function TeacherForm({ teacher, say, onDone }: { teacher?: Teacher; say: Say; onDone: (how: Closed) => void }) {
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
      onDone("saved");
    },
    onError: (error) =>
      say("teachers", error instanceof ApiError && error.status === 409 ? "settings.teachers.exists" : "common.saveError", "error"),
  });

  const remove = useMutation({
    mutationFn: (id: string) => call(api.DELETE("/api/me/teachers/{teacher_id}", { params: { path: { teacher_id: id } } })),
    onSuccess: async () => {
      await refresh();
      say("teachers", "settings.teachers.removed", "success", { name: teacher?.name ?? "" });
      onDone("removed");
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

  const escape = (event: KeyboardEvent) => {
    if (event.key !== "Escape") return;
    event.preventDefault();
    onDone("cancelled");
  };

  const busy = saveTeacher.isPending || remove.isPending;
  const emailMessage = invalid ? emailError(draft.email) : null;
  return (
    <form className={styles.teacherForm} onSubmit={submit} onKeyDown={escape} noValidate>
      <TextField
        label={t("settings.teachers.name")}
        autoComplete="off"
        autoFocus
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
        maxLength={MAX_EMAIL + 1}
        placeholder={t("settings.teachers.emailPlaceholder")}
        value={draft.email}
        error={emailMessage ? t(emailMessage) : null}
        onChange={(event) => setDraft({ ...draft, email: event.target.value })}
      />
      <div className={styles.formActions}>
        <Button type="submit" size="medium" disabled={busy}>
          {t("common.save")}
        </Button>
        <Button variant="secondary" size="medium" disabled={busy} onClick={() => onDone("cancelled")}>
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
