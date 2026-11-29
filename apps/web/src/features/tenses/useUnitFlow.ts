import { useState } from "react";
import { useCompleteTenseStep, useStartTensePractice, type AckStep, type PracticeRun, type TenseUnit } from "@/platform/api/queries";
import { PRACTICE_NOTICE, saveNotice } from "@/platform/api/retry";

export type UnitFlow = ReturnType<typeof useUnitFlow>;

export function useUnitFlow(unit: TenseUnit) {
  const complete = useCompleteTenseStep(unit.id);
  const start = useStartTensePractice(unit.id);
  const [started, setStarted] = useState<PracticeRun | null>(null);
  const [result, setResult] = useState<PracticeRun | null>(null);
  const resumed = unit.practice.run && unit.practice.run.id !== result?.id ? unit.practice.run : null;
  if (resumed && !started) setStarted(resumed);
  const error = start.error ?? complete.error;
  const busy = complete.isPending || start.isPending;

  const acknowledge = (step: AckStep, then: () => void) => {
    if (busy) return;
    start.reset();
    if (unit.steps[step - 1]?.done) then();
    else complete.mutate(step, { onSuccess: then });
  };
  const practise = (then: () => void) =>
    acknowledge(2, () => {
      complete.reset();
      start.mutate(undefined, {
        onSuccess: (run) => {
          setResult(null);
          setStarted(run);
          then();
        },
      });
    });
  const finish = (run: PracticeRun) => {
    setStarted(null);
    setResult(run);
  };

  return {
    run: started,
    result,
    busy,
    notice: saveNotice(error, PRACTICE_NOTICE),
    acknowledge,
    practise,
    finish,
    clearResult: () => setResult(null),
  };
}
