import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import en from "@/copy/en.json";
import { isCopyKey, t, tOr, tPlural, tRich } from "@/platform/copy";
import { productName } from "@/platform/product";

describe("copy", () => {
  it("resolves the product name token in one place", () => {
    expect(t("auth.confirm.title")).toBe(`Continue to ${productName}`);
  });

  it("fills variables and keeps unknown tokens visible", () => {
    expect(t("auth.expired.to", { email: "minh.tran@example.com" })).toBe("To minh.tran@example.com");
    expect(t("auth.expired.to")).toBe("To {email}");
  });

  it("falls back for keys the API sends that the copy file lacks", () => {
    expect(isCopyKey("onboarding.role.techLead")).toBe(true);
    expect(tOr("onboarding.role.astronaut", "astronaut")).toBe("astronaut");
  });

  it("places elements inside a sentence", () => {
    const html = renderToStaticMarkup(tRich("auth.sent.linkSentTo", { email: "<b>x</b>" }));
    expect(html).toContain("Link sent to &lt;b&gt;x&lt;/b&gt;.");
  });

  it("picks the plural form by count", () => {
    expect(tPlural("today.step.warmUp.title", 1, { count: 1 })).toBe("Warm-up · 1 phrase");
    expect(tPlural("today.step.warmUp.title", 6, { count: 6 })).toBe("Warm-up · 6 phrases");
  });

  it("has an other form for every one form", () => {
    const keys = Object.keys(en);
    const bases = keys.filter((key) => key.endsWith(".one")).map((key) => key.slice(0, -".one".length));
    expect(bases.filter((base) => !keys.includes(`${base}.other`))).toEqual([]);
  });

  it("uses only the registry prefixes for keys", () => {
    const prefixes = /^(auth|onboarding|settings|today|phrases|tenses|practice|common)\./;
    expect(Object.keys(en).filter((key) => !prefixes.test(key))).toEqual([]);
  });

  it("never hard-codes the product name in copy", () => {
    expect(Object.values(en).filter((value) => value.toLowerCase().includes(productName.toLowerCase()))).toEqual([]);
  });
});
