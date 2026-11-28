import { afterEach, describe, expect, it } from "vitest";
import { STORAGE_KEYS } from "@/platform/storage";
import { appearanceBootScript, applyAppearance, isAppearance, storedAppearance } from "@/platform/theme";

afterEach(() => {
  localStorage.clear();
  delete document.documentElement.dataset.theme;
});

describe("AC-10.7 appearance", () => {
  it("applies the theme to <html> and remembers it", () => {
    applyAppearance("dark");
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(localStorage.getItem(STORAGE_KEYS.appearance)).toBe("dark");
    expect(storedAppearance()).toBe("dark");
  });

  it("defaults to System for missing or unknown values", () => {
    expect(storedAppearance()).toBe("system");
    localStorage.setItem(STORAGE_KEYS.appearance, "sepia");
    expect(storedAppearance()).toBe("system");
    expect(isAppearance("sepia")).toBe(false);
  });

  it("restores the saved theme before the app loads", () => {
    localStorage.setItem(STORAGE_KEYS.appearance, "light");
    new Function(appearanceBootScript)();
    expect(document.documentElement.dataset.theme).toBe("light");
  });
});
