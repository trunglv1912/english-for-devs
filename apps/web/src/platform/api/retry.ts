import { ApiError } from "@/platform/api/client";
import { t, type CopyKey } from "@/platform/copy";

export const isConflict = (error: unknown) => error instanceof ApiError && error.status === 409;
export const mayHaveSaved = (error: unknown) => error instanceof ApiError && (error.status === 0 || error.status >= 500);
export const isGone = (error: unknown) => error instanceof ApiError && (error.status === 404 || (error.status === 409 && error.code === "unit_locked"));

export type Attempt = { key: string; id: string };

export function attemptFor(previous: Attempt | null, key: string, lastError: unknown, newId: () => string = () => crypto.randomUUID()): Attempt {
  return previous?.key === key && mayHaveSaved(lastError) ? previous : { key, id: newId() };
}

type NoticeKeys = { stale: CopyKey; failed: CopyKey };
export type SaveNotice = { text: string; tone: "neutral" | "error" };

export const PRACTICE_NOTICE: NoticeKeys = { stale: "practice.feedback.stale", failed: "practice.feedback.saveError" };
export const REVIEW_NOTICE: NoticeKeys = { stale: "phrases.review.stale", failed: "phrases.review.saveError" };

export function saveNotice(error: unknown, keys: NoticeKeys): SaveNotice {
  if (!error) return { text: "", tone: "neutral" };
  return isConflict(error) ? { text: t(keys.stale), tone: "neutral" } : { text: t(keys.failed), tone: "error" };
}
