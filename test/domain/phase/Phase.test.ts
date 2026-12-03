import { describe, it, expect } from "vitest";
import fc from "fast-check";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import {
  GRILLING_PHASE_ID,
  PLANNING_PHASE_ID,
  REJECTION_FEEDBACK,
  aGrillMeResult,
  aPhase,
  aPhaseWithResult,
  aReprovedPhaseWithResult,
  aReworkedPhase,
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
      const phase = anInProgressPhase();

      expect(phase.withResult(aGrillMeResult())).toEqual(
        anInProgressPhaseWithResult(),
      );
    });

    it("should preserve the original id, type, and state", () => {
      const phase = anInProgressPhase();

      expect(phase.withResult(aGrillMeResult())).toEqual(
        anInProgressPhaseWithResult(),
      );
    });

    it("should not mutate the original Phase", () => {
      const phase = anInProgressPhase();

      phase.withResult(aGrillMeResult());

      expect(phase).toEqual(anInProgressPhase());
    });

    it("should reject a phase that is not in progress", () => {
      const phase = aPhaseWithResult();

      expect(() => phase.withResult(aGrillMeResult())).toThrow(
        "Cannot set result: phase is not in progress",
      );
    });
  });

  describe("submit", () => {
    it("should move an in progress phase with a result to awaiting approval", () => {
      const phase = anInProgressPhaseWithResult();

      expect(phase.submit().state).toEqual("AWAITING_APPROVAL");
    });

    it("should reject a phase without a result", () => {
      const phase = anInProgressPhase();

      expect(() => phase.submit()).toThrow("Cannot submit phase: result is required");
    });

    it("should reject a phase that is not in progress", () => {
      const phase = aPhaseWithResult();

      expect(() => phase.submit()).toThrow(
        "Cannot submit phase: phase is not in progress",
      );
    });

    it("should not mutate the original Phase", () => {
      const phase = anInProgressPhaseWithResult();

      phase.submit();

      expect(phase).toEqual(anInProgressPhaseWithResult());
    });
  });

  describe("approve", () => {
    it("should carry the result field through approval", () => {
      const phase = aPhaseWithResult();

      expect(phase.approve()).toEqual(anApprovedPhaseWithResult());
    });

    it("should reject a phase that is not awaiting approval", () => {
      const phase = anInProgressPhaseWithResult();

      expect(() => phase.approve()).toThrow(
        "Cannot approve phase: phase is not awaiting approval",
      );
    });
  });

  describe("reject", () => {
    it("should move an awaiting phase to REPROVED keeping the result and the feedback", () => {
      const phase = aPhaseWithResult();

      expect(phase.reject(REJECTION_FEEDBACK)).toEqual(aReprovedPhaseWithResult());
    });

    it("should reject a phase without feedback", () => {
      const phase = aPhaseWithResult();

      expect(() => phase.reject("  ")).toThrow(
        "Cannot reject phase: feedback is required",
      );
    });

    it("should reject a phase that is not awaiting approval", () => {
      const phase = anInProgressPhaseWithResult();

      expect(() => phase.reject(REJECTION_FEEDBACK)).toThrow(
        "Cannot reject phase: phase is not awaiting approval",
      );
    });

    it("should not mutate the original Phase", () => {
      const phase = aPhaseWithResult();

      phase.reject(REJECTION_FEEDBACK);

      expect(phase).toEqual(aPhaseWithResult());
    });
  });

  describe("rework", () => {
    it("should move a reproved phase back to IN_PROGRESS keeping the result and the feedback", () => {
      const phase = aReprovedPhaseWithResult();

      expect(phase.rework()).toEqual(aReworkedPhase());
    });

    it("should reject a phase that is in progress", () => {
      const phase = anInProgressPhase();

      expect(() => phase.rework()).toThrow(
        "Cannot rework phase: phase is not reproved",
      );
    });

    it("should reject a phase that is awaiting approval", () => {
      const phase = aPhase();

      expect(() => phase.rework()).toThrow(
        "Cannot rework phase: phase is not reproved",
      );
    });

    it("should reject an approved phase", () => {
      const phase = anApprovedPhaseWithResult();

      expect(() => phase.rework()).toThrow(
        "Cannot rework phase: phase is not reproved",
      );
    });

    it("should not mutate the original Phase", () => {
      const phase = aReprovedPhaseWithResult();

      phase.rework();

      expect(phase).toEqual(aReprovedPhaseWithResult());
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
