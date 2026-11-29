"use client";

import { useState, type ReactNode } from "react";
import { Button, ButtonLink } from "@/components/Button/Button";
import { Dialog } from "@/components/Dialog/Dialog";
import { SessionBar } from "@/components/SessionBar/SessionBar";
import { SessionHeader } from "@/components/SessionHeader/SessionHeader";
import type { StudySession, StudyStep } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { useDialog } from "@/platform/dialog";
import { finishLabel } from "@/features/study/study";
import styles from "./study.module.css";

type Progress = { label: string; text: string; position: number; total: number };

type FrameProps = {
  session: StudySession;
  step: StudyStep;
  progress: Progress;
  finishDisabled: boolean;
  onFinish: () => void;
  children: ReactNode | ((leaveTo: (href: string) => void) => ReactNode);
};

const HOME = "/today/";

export function SessionFrame({ session, step, progress, finishDisabled, onFinish, children }: FrameProps) {
  const leave = useDialog();
  const [target, setTarget] = useState(HOME);
  const leaveTo = (href: string) => {
    setTarget(href);
    leave.open();
  };
  const leaveHome = () => leaveTo(HOME);
  return (
    <main className={styles.session}>
      <div className={styles.phoneOnly}>
        <SessionHeader
          leaveLabel={t("today.bar.leave")}
          progressLabel={progress.label}
          countText={progress.text}
          position={progress.position}
          total={progress.total}
          onLeave={leaveHome}
        />
      </div>
      <div className={styles.body}>
        <div className={styles.wideOnly}>
          <SessionBar
            label={t("today.bar.label")}
            stepText={t("today.bar.step", { step: step.position, total: session.steps.length })}
            steps={session.steps.length}
            current={step.position}
            exitLabel={t("today.bar.exit")}
            finishLabel={t(finishLabel(session, step))}
            finishDisabled={finishDisabled}
            onExit={leaveHome}
            onFinish={onFinish}
          />
        </div>
        {typeof children === "function" ? children(leaveTo) : children}
      </div>
      <Dialog
        dialogRef={leave.ref}
        title={t("today.leave.title")}
        body={t("today.leave.body")}
        sheet
        actions={
          <>
            <Button onClick={leave.close}>{t("today.leave.keep")}</Button>
            <ButtonLink href={target} variant="secondary">
              {t("today.leave.leave")}
            </ButtonLink>
          </>
        }
      />
    </main>
  );
}
