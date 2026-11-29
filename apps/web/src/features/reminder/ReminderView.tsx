"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, ButtonLink } from "@/components/Button/Button";
import { Card } from "@/components/Card/Card";
import { RadioCards } from "@/components/Choice/Choice";
import { CenteredPage, Muted } from "@/components/Page/Page";
import { Loading, LiveRegion, Notice } from "@/components/Status/Status";
import { ApiError } from "@/platform/api/client";
import { useChangeReminder, useReminderLink, type ReminderLink } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { useFocusOnChange, useForgetParam } from "@/platform/effects";
import styles from "./reminder.module.css";

function ReminderFromUrl() {
  const params = useSearchParams();
  const [opened] = useState(() => ({ token: params.get("t") ?? "", focusStop: params.get("stop") === "1" }));
  return <ReminderView token={opened.token} focusStop={opened.focusStop} />;
}

export function ReminderPage() {
  return (
    <Suspense>
      <ReminderFromUrl />
    </Suspense>
  );
}

function hasStatus(error: unknown, statuses: number[]): boolean {
  return error instanceof ApiError && statuses.includes(error.status);
}

export function ReminderView({ token, focusStop }: { token: string; focusStop: boolean }) {
  const link = useReminderLink(token);
  const change = useChangeReminder(token);
  const lostByChange = hasStatus(change.error, [400]);
  const titleRef = useFocusOnChange<HTMLHeadingElement>(lostByChange);
  useForgetParam("t", link.isFetched);
  const invalid = token === "" || hasStatus(link.error, [400, 422]) || lostByChange;
  return (
    <CenteredPage footer={<Muted center>{t("common.privacyLine")}</Muted>}>
      <Card labelledBy="reminder-title">
        <div className={styles.stack}>
          <h1 id="reminder-title" ref={titleRef} tabIndex={-1} className={styles.title}>
            {t("today.reminder.title")}
          </h1>
          {invalid ? <InvalidLink announce={lostByChange} /> : <ReminderBody link={link} change={change} focusStop={focusStop} />}
        </div>
      </Card>
    </CenteredPage>
  );
}

function ReminderBody({ link, change, focusStop }: { link: ReturnType<typeof useReminderLink>; change: Change; focusStop: boolean }) {
  if (link.data) return <ReminderForm link={link.data} change={change} focusStop={focusStop} />;
  if (!link.isError) return <Loading label={t("common.loading")} />;
  return (
    <Notice
      title={t("common.loadError.title")}
      body={t("common.loadError.body")}
      action={
        <span>
          <Button variant="secondary" size="medium" onClick={() => void link.refetch()}>
            {t("common.retry")}
          </Button>
        </span>
      }
    />
  );
}

function InvalidLink({ announce }: { announce: boolean }) {
  return (
    <>
      <p className={styles.secondary} role={announce ? "alert" : undefined}>
        {t("today.reminder.invalid")}
      </p>
      <span>
        <ButtonLink href="/signin/" size="medium">
          {t("today.reminder.signIn")}
        </ButtonLink>
      </span>
    </>
  );
}

type Change = ReturnType<typeof useChangeReminder>;

function outcome(change: Change): { text: string; tone: "success" | "error" | "neutral" } {
  if (change.isError) return { text: t("common.saveError"), tone: "error" };
  if (!change.isSuccess) return { text: "", tone: "neutral" };
  const time = change.data.reminder_time;
  return { text: time ? t("today.reminder.saved", { time }) : t("today.reminder.stopped"), tone: "success" };
}

function ReminderForm({ link, change, focusStop }: { link: ReminderLink; change: Change; focusStop: boolean }) {
  const [picked, setPicked] = useState<string | null>(null);
  const stopRef = useFocusOnChange<HTMLButtonElement>("stop", focusStop);
  const justStopped = change.isSuccess && change.data.reminder_time === null ? change.submittedAt : 0;
  const saveRef = useFocusOnChange<HTMLButtonElement>(justStopped);
  const selected = picked ?? link.reminder_time ?? "";
  const status = outcome(change);
  const busy = change.isPending;
  const cannotSave = busy || selected === "";
  return (
    <>
      <p className={styles.secondary}>{link.reminder_time ? t("today.reminder.current", { time: link.reminder_time }) : t("today.reminder.off")}</p>
      <LiveRegion tone={status.tone}>{status.text}</LiveRegion>
      <RadioCards
        legend={t("today.reminder.time.label")}
        choices={link.options.map((time) => ({ value: time, label: time }))}
        value={selected}
        onChange={setPicked}
        columns="auto"
      />
      <div className={styles.actions}>
        <Button ref={saveRef} aria-disabled={cannotSave} onClick={() => cannotSave || change.mutate(selected)}>
          {t("today.reminder.save")}
        </Button>
        {link.reminder_time && (
          <Button ref={stopRef} variant="secondary" aria-disabled={busy} onClick={() => busy || change.mutate(null)}>
            {t("today.reminder.stop")}
          </Button>
        )}
      </div>
    </>
  );
}
