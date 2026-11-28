"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";
import { Button } from "@/components/Button/Button";
import { Card } from "@/components/Card/Card";
import { TextField } from "@/components/Field/Field";
import { CenteredPage, Muted } from "@/components/Page/Page";
import { LiveRegion } from "@/components/Status/Status";
import { t, tRich } from "@/platform/copy";
import { readStored, STORAGE_KEYS } from "@/platform/storage";
import { emailProblem, suggestEmail, type TypoSuggestion } from "@/features/auth/emailTypo";
import { SentView } from "@/features/auth/SentView";
import { useSendLink } from "@/features/auth/useSendLink";
import { useSession } from "@/features/session/useSession";
import styles from "./auth.module.css";

const PROBLEM_COPY = {
  required: "auth.signIn.emailRequired",
  invalid: "auth.signIn.emailInvalid",
  tooLong: "auth.signIn.emailTooLong",
} as const;

function SignInFromUrl() {
  return <SignInView expired={useSearchParams().get("expired") === "1"} />;
}

export function SignInPage() {
  return (
    <Suspense>
      <SignInFromUrl />
    </Suspense>
  );
}

export function SignInView({ expired: expiredParam }: { expired: boolean }) {
  useSession("guest");
  const [known] = useState(() => readStored("session", STORAGE_KEYS.lastEmail));
  const expired = expiredParam && known !== null;
  const [email, setEmail] = useState(known ?? "");
  const [problem, setProblem] = useState<keyof typeof PROBLEM_COPY | null>(null);
  const [suggestion, setSuggestion] = useState<TypoSuggestion | null>(null);
  const [sentTo, setSentTo] = useState<string | null>(null);
  const send = useSendLink();

  const sendTo = (address: string) => {
    setSuggestion(null);
    send.mutate(address, { onSuccess: () => setSentTo(address) });
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const address = email.trim().toLowerCase();
    const found = emailProblem(address);
    setProblem(found);
    if (found) return;
    const typo = suggestEmail(address);
    if (typo) setSuggestion(typo);
    else sendTo(address);
  };

  const footer = <Muted center>{t("common.privacyLine")}</Muted>;

  if (sentTo) {
    return (
      <CenteredPage footer={footer}>
        <Card>
          <SentView email={sentTo} onChangeEmail={() => setSentTo(null)} />
        </Card>
      </CenteredPage>
    );
  }

  return (
    <CenteredPage footer={footer}>
      <Card labelledBy="signin-title">
        <form className={styles.form} onSubmit={submit} noValidate>
          <div className={styles.stack}>
            <h1 id="signin-title" className={styles.title}>
              {expired ? t("auth.signIn.expiredTitle") : t("auth.signIn.title")}
            </h1>
            <p className={styles.secondary}>{expired ? t("auth.signIn.expiredSubtitle") : t("auth.signIn.subtitle")}</p>
          </div>
          <TextField
            label={t("auth.signIn.emailLabel")}
            type="email"
            name="email"
            autoComplete="email"
            inputMode="email"
            autoCapitalize="none"
            spellCheck={false}
            placeholder={t("auth.signIn.emailPlaceholder")}
            value={email}
            error={problem ? t(PROBLEM_COPY[problem]) : null}
            onChange={(event) => {
              setEmail(event.target.value);
              setSuggestion(null);
            }}
          />
          {suggestion && (
            <div className={styles.suggestion} role="group" aria-labelledby="typo-title">
              <p id="typo-title" className={styles.suggestionTitle}>
                {t("auth.typo.title", { domain: suggestion.domain })}
              </p>
              <div className={styles.actions}>
                <Button
                  size="medium"
                  onClick={() => {
                    setEmail(suggestion.email);
                    sendTo(suggestion.email);
                  }}
                >
                  {t("auth.typo.use", { email: suggestion.email })}
                </Button>
                <Button variant="secondary" size="medium" onClick={() => sendTo(email.trim().toLowerCase())}>
                  {t("auth.typo.keep")}
                </Button>
              </div>
            </div>
          )}
          {!suggestion && (
            <Button type="submit" block disabled={send.isPending}>
              {send.isPending ? t("auth.signIn.sending") : expired ? t("auth.signIn.sendLink") : t("auth.signIn.continue")}
            </Button>
          )}
          <LiveRegion tone="error">{send.isError ? t("auth.signIn.networkError") : ""}</LiveRegion>
          <p className={styles.muted}>{t("auth.signIn.sameStep")}</p>
          <p className={styles.fine}>
            {tRich("auth.signIn.consent", {
              terms: <a href="#terms">{t("auth.signIn.terms")}</a>,
              privacy: <a href="#privacy">{t("auth.signIn.privacy")}</a>,
            })}
          </p>
        </form>
      </Card>
    </CenteredPage>
  );
}
