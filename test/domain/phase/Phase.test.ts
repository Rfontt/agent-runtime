import { describe, it, expect } from "vitest";
import fc from "fast-check";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import {
  GRILLING_PHASE_ID,
  PLANNING_PHASE_ID,
  aGrillMeResult,
  aPhase,
  aPhaseWithResult,
  anInProgressPhase,
  anInProgressPhaseWithResult,
  anApprovedPhaseWithResult,
} from "./PhaseTestFixture.ts";

describe("Phase", () => {
  describe("construction", () => {
    it("should assign the given values", () => {
      const phase = new Phase(
        GRILLING_PHASE_ID,
        "GRILLING",
        "AWAITING_APPROVAL",
        aGrillMeResult(),
      );

      expect(phase).toEqual(aPhaseWithResult());
    });

    it("should leave the result undefined when none is given", () => {
      const phase = new Phase(GRILLING_PHASE_ID, "GRILLING", "AWAITING_APPROVAL");

      expect(phase).toEqual(aPhase());
    });
  });

  describe("withResult", () => {
    it("should return a new Phase with the given result", () => {
      const phase = aPhase();

      expect(phase.withResult(aGrillMeResult())).toEqual(aPhaseWithResult());
    });

    it("should preserve the original id, type, and state", () => {
      const phase = anInProgressPhase();

      expect(phase.withResult(aGrillMeResult())).toEqual(
        anInProgressPhaseWithResult(),
      );
    });

    it("should not mutate the original Phase", () => {
      const phase = aPhase();

      phase.withResult(aGrillMeResult());

      expect(phase).toEqual(aPhase());
    });
  });

  describe("approve", () => {
    it("should carry the result field through approval", () => {
      const phase = aPhaseWithResult();

      expect(phase.approve()).toEqual(anApprovedPhaseWithResult());
    });
  });

  describe("PhaseId equality", () => {
    it("should consider the same PhaseId equal to itself", () => {
      fc.assert(
        fc.property(fc.uuid(), (value) => {
          const phaseId = new PhaseId(value);

          expect(phaseId.equals(phaseId)).toEqual(true);
        }),
      );
    });

    it("should be symmetric regardless of comparison order", () => {
      fc.assert(
        fc.property(fc.uuid(), fc.uuid(), (firstIdValue, secondIdValue) => {
          const firstPhaseId = new PhaseId(firstIdValue);
          const secondPhaseId = new PhaseId(secondIdValue);

          expect(firstPhaseId.equals(secondPhaseId)).toEqual(
            secondPhaseId.equals(firstPhaseId),
          );
        }),
      );
    });

    it("should consider two PhaseIds with the same value as equal", () => {
      const sameGrillingPhaseId = new PhaseId(GRILLING_PHASE_ID.value);

      expect(GRILLING_PHASE_ID.equals(sameGrillingPhaseId)).toEqual(true);
    });

    it("should consider two PhaseIds with different values as not equal", () => {
      expect(GRILLING_PHASE_ID.equals(PLANNING_PHASE_ID)).toEqual(false);
    });
  });
});
