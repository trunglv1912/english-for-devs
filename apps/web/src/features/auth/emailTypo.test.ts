import { describe, expect, it } from "vitest";
import { emailProblem, suggestEmail } from "@/features/auth/emailTypo";

describe("A5 email typo suggestion", () => {
  it.each([
    ["minh@gmial.com", "minh@gmail.com"],
    ["minh@gmail.con", "minh@gmail.com"],
    ["minh@hotmial.com", "minh@hotmail.com"],
    ["minh@outlok.com", "minh@outlook.com"],
    ["minh@yaho.com", "minh@yahoo.com"],
  ])("suggests a fix for %s", (typed, fixed) => {
    expect(suggestEmail(typed)?.email).toBe(fixed);
  });

  it.each(["minh.tran@example.com", "minh@gmail.com", "minh@mail.com", "minh@company.vn", "not-an-email"])(
    "leaves %s alone",
    (typed) => {
      expect(suggestEmail(typed)).toBeNull();
    },
  );

  it("names the suggested domain", () => {
    expect(suggestEmail("minh.tran@gmial.com")).toEqual({ domain: "gmail.com", email: "minh.tran@gmail.com" });
  });
});

describe("email validation", () => {
  it("asks for an email when empty", () => {
    expect(emailProblem("  ")).toBe("required");
  });

  it("rejects an address without a domain", () => {
    expect(emailProblem("minh@")).toBe("invalid");
  });

  it("accepts a plain address", () => {
    expect(emailProblem("minh.tran@example.com")).toBeNull();
  });
});
