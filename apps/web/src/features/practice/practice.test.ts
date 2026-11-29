import { describe, expect, it } from "vitest";
import { ApiError } from "@/platform/api/client";
import { chooseItem } from "@/platform/testing";
import { attemptFor, correctOption, feedbackHead, fillGap, gapParts, hintOf, isConflict, isRight, mayHaveSaved } from "@/features/practice/practice";

describe("practice prompts", () => {
  it("splits a gap prompt and reads its hint", () => {
    expect(gapParts("Yesterday I ___ (write) the tests.")).toEqual(["Yesterday I ", " the tests."]);
    expect(hintOf("Yesterday I ___ (write) the tests.")).toBe("(write)");
    expect(gapParts("Yesterday I deploy the new version.")).toBeNull();
    expect(fillGap("We ___ the fix last night.", "shipped")).toBe("We shipped the fix last night.");
  });

  it("finds the right option from the model sentence", () => {
    expect(correctOption(chooseItem, "We shipped the fix last night.")).toBe("shipped");
    expect(correctOption(chooseItem, "shipping")).toBe("shipping");
    expect(correctOption(chooseItem, "Something else.")).toBeNull();
  });
});

describe("answer ids (X6)", () => {
  const newId = () => "fresh";

  it("reuses the id for the same item after no response or a 5xx", () => {
    const previous = { item: "P1", id: "first" };
    expect(attemptFor(previous, "P1", new ApiError(0, "network_error"), newId)).toBe(previous);
    expect(attemptFor(previous, "P1", new ApiError(503, "network_error"), newId)).toBe(previous);
  });

  it("takes a new id for a new item, a 4xx or no error", () => {
    const previous = { item: "P1", id: "first" };
    expect(attemptFor(previous, "P2", new ApiError(0, "network_error"), newId)).toEqual({ item: "P2", id: "fresh" });
    expect(attemptFor(previous, "P1", new ApiError(409, "network_error"), newId)).toEqual({ item: "P1", id: "fresh" });
    expect(attemptFor(previous, "P1", null, newId)).toEqual({ item: "P1", id: "fresh" });
    expect(attemptFor(null, "P1", null, newId)).toEqual({ item: "P1", id: "fresh" });
  });

  it("tells a conflict from a save that may have landed", () => {
    expect(isConflict(new ApiError(409, "network_error"))).toBe(true);
    expect(mayHaveSaved(new ApiError(409, "network_error"))).toBe(false);
    expect(mayHaveSaved(new Error("boom"))).toBe(false);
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
