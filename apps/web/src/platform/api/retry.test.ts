import { describe, expect, it } from "vitest";
import { ApiError } from "@/platform/api/client";
import { attemptFor, isConflict, isGone, mayHaveSaved, PRACTICE_NOTICE, saveNotice } from "@/platform/api/retry";

describe("write ids (X6)", () => {
  const newId = () => "fresh";

  it("reuses the id for the same key after no response or a 5xx", () => {
    const previous = { key: "P1", id: "first" };
    expect(attemptFor(previous, "P1", new ApiError(0, "network_error"), newId)).toBe(previous);
    expect(attemptFor(previous, "P1", new ApiError(503, "network_error"), newId)).toBe(previous);
  });

  it("takes a new id for a new key, a 4xx or no error", () => {
    const previous = { key: "P1", id: "first" };
    expect(attemptFor(previous, "P2", new ApiError(0, "network_error"), newId)).toEqual({ key: "P2", id: "fresh" });
    expect(attemptFor(previous, "P1", new ApiError(409, "network_error"), newId)).toEqual({ key: "P1", id: "fresh" });
    expect(attemptFor(previous, "P1", null, newId)).toEqual({ key: "P1", id: "fresh" });
    expect(attemptFor(null, "P1", null, newId)).toEqual({ key: "P1", id: "fresh" });
  });

  it("tells a conflict, a missing resource and a save that may have landed apart", () => {
    expect(isConflict(new ApiError(409, "network_error"))).toBe(true);
    expect(mayHaveSaved(new ApiError(409, "network_error"))).toBe(false);
    expect(mayHaveSaved(new Error("boom"))).toBe(false);
    expect([404, 422].map((status) => isGone(new ApiError(status, "not_found")))).toEqual([true, false]);
    expect([isGone(new ApiError(409, "unit_locked")), isGone(new ApiError(409, "answer_conflict"))]).toEqual([true, false]);
  });

  it("words the notice by error", () => {
    expect(saveNotice(null, PRACTICE_NOTICE)).toEqual({ text: "", tone: "neutral" });
    expect(saveNotice(new ApiError(409, "network_error"), PRACTICE_NOTICE)).toEqual({ text: "Updated on another device.", tone: "neutral" });
    expect(saveNotice(new ApiError(503, "network_error"), PRACTICE_NOTICE)).toEqual({ text: "We couldn’t save that. Try again.", tone: "error" });
  });
});
