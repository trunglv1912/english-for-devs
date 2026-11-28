import { STORAGE_KEYS, writeStored } from "@/platform/storage";

export function leaveToSignIn(): void {
  writeStored("session", STORAGE_KEYS.lastEmail, null);
  window.location.assign("/signin/");
}
