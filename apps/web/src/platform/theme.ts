import { readStored, STORAGE_KEYS, writeStored } from "@/platform/storage";

export const APPEARANCES = ["system", "light", "dark"] as const;
export type Appearance = (typeof APPEARANCES)[number];

export function isAppearance(value: string | null | undefined): value is Appearance {
  return APPEARANCES.some((appearance) => appearance === value);
}

export function storedAppearance(): Appearance {
  const value = readStored("local", STORAGE_KEYS.appearance);
  return isAppearance(value) ? value : "system";
}

export function applyAppearance(appearance: Appearance): void {
  document.documentElement.dataset.theme = appearance;
  writeStored("local", STORAGE_KEYS.appearance, appearance);
}

export const appearanceBootScript = `try{var a=localStorage.getItem(${JSON.stringify(STORAGE_KEYS.appearance)});document.documentElement.dataset.theme=a==="light"||a==="dark"?a:"system"}catch(e){document.documentElement.dataset.theme="system"}`;
