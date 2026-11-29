import { describe, expect, it } from "vitest";
import { chooseItem } from "@/platform/testing";
import { correctOption, feedbackHead, fillGap, gapAnswer, gapParts, hintOf, isRight } from "@/features/practice/practice";

describe("practice prompts", () => {
  it("splits a gap prompt and reads its hint", () => {
    expect(gapParts("Yesterday I ___ (write) the tests.")).toEqual(["Yesterday I ", " the tests."]);
    expect(hintOf("Yesterday I ___ (write) the tests.")).toBe("(write)");
    expect(gapParts("Yesterday I deploy the new version.")).toBeNull();
    expect(fillGap("We ___ the fix last night.", "shipped")).toBe("We shipped the fix last night.");
  });

  it("reads the gap like the API: a hint only after one space", () => {
    expect(gapParts("I ___(write) it.")).toEqual(["I ", "(write) it."]);
    expect(hintOf("I ___(write) it.")).toBe("");
    expect(fillGap("I ___(write) it.", "wrote")).toBe("I wrote(write) it.");
  });

  it("finds the words that fill the gap in the model sentence (B5)", () => {
    expect(gapAnswer("Yesterday I ___ (write) the tests.", "Yesterday I wrote the tests.")).toBe("wrote");
    expect(gapAnswer("We ___ the fix last night.", "We shipped the fix last night.")).toBe("shipped");
    expect(gapAnswer("We ___ the fix last night.", "Something else.")).toBeNull();
    expect(gapAnswer("No gap here.", "No gap here.")).toBeNull();
  });

  it("finds the right option from the model sentence", () => {
    expect(correctOption(chooseItem, "We shipped the fix last night.")).toBe("shipped");
    expect(correctOption(chooseItem, "shipping")).toBe("shipping");
    expect(correctOption(chooseItem, "Something else.")).toBeNull();
  });
});

describe("feedback heads", () => {
  it("maps each outcome to its head and rightness (D27)", () => {
    expect(feedbackHead("right")).toBe("practice.feedback.right");
    expect(feedbackHead("also")).toBe("practice.feedback.also");
    expect(feedbackHead("wrong")).toBe("practice.feedback.wrong");
    expect(feedbackHead("check")).toBe("practice.feedback.compare");
    expect([isRight("right"), isRight("also"), isRight("wrong"), isRight("check")]).toEqual([true, true, false, false]);
  });
});
