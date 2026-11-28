import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import en from "@/copy/en.json";
import { isCopyKey, t, tOr, tRich } from "@/platform/copy";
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

  it("uses only the registry prefixes for keys", () => {
    const prefixes = /^(auth|onboarding|settings|today|common)\./;
    expect(Object.keys(en).filter((key) => !prefixes.test(key))).toEqual([]);
  });

  it("never hard-codes the product name in copy", () => {
    expect(Object.values(en).filter((value) => value.toLowerCase().includes(productName.toLowerCase()))).toEqual([]);
  });
});
