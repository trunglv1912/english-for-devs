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
import { useFocusOnChange } from "@/platform/effects";
import styles from "./reminder.module.css";

function ReminderFromUrl() {
  const params = useSearchParams();
  return <ReminderView token={params.get("t") ?? ""} focusStop={params.get("stop") === "1"} />;
}

export function ReminderPage() {
  return (
    <Suspense>
      <ReminderFromUrl />
    </Suspense>
  );
}

function isInvalid(error: unknown): boolean {
  return error instanceof ApiError && error.status === 400;
}

export function ReminderView({ token, focusStop }: { token: string; focusStop: boolean }) {
  const link = useReminderLink(token);
  const change = useChangeReminder(token);
  const invalid = token === "" || isInvalid(link.error) || isInvalid(change.error);
  return (
    <CenteredPage footer={<Muted center>{t("common.privacyLine")}</Muted>}>
      <Card labelledBy="reminder-title">
        <div className={styles.stack}>
          <h1 id="reminder-title" className={styles.title}>
            {t("today.reminder.title")}
          </h1>
          {invalid && <InvalidLink />}
          {!invalid && link.isError && (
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
          )}
          {!invalid && !link.isError && !link.data && <Loading label={t("common.loading")} />}
          {!invalid && link.data && <ReminderForm link={link.data} change={change} focusStop={focusStop} />}
        </div>
      </Card>
    </CenteredPage>
  );
}

function InvalidLink() {
  return (
    <>
      <p className={styles.secondary}>{t("today.reminder.invalid")}</p>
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
  const selected = picked ?? link.reminder_time ?? link.options[0] ?? "";
  const status = outcome(change);
  return (
    <>
      <p className={styles.secondary}>{link.reminder_time ? t("today.reminder.current", { time: link.reminder_time }) : t("today.reminder.off")}</p>
      <RadioCards
        legend={t("today.reminder.time.label")}
        choices={link.options.map((time) => ({ value: time, label: time }))}
        value={selected}
        onChange={setPicked}
        columns="auto"
      />
      <div className={styles.actions}>
        <Button disabled={change.isPending || !selected} onClick={() => change.mutate(selected)}>
          {t("today.reminder.save")}
        </Button>
        <Button ref={stopRef} variant="secondary" disabled={change.isPending} onClick={() => change.mutate(null)}>
          {t("today.reminder.stop")}
        </Button>
      </div>
      <LiveRegion tone={status.tone}>{status.text}</LiveRegion>
    </>
  );
}
