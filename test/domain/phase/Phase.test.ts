import { describe, it, expect } from "vitest";
import fc from "fast-check";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import {
  GRILLING_PHASE_ID,
  PLANNING_PHASE_ID,
  aPhase,
  aPhaseWithParams,
} from "./PhaseTestFixture.ts";

describe("Phase", () => {
  describe("construction", () => {
    it("should assign the given PhaseId", () => {
      const phase = aPhaseWithParams({ id: GRILLING_PHASE_ID });

      expect(phase.id).toBe(GRILLING_PHASE_ID);
    });

    it("should assign the given PhaseType", () => {
      const planningPhase = aPhaseWithParams({ type: "PLANNING" });

      expect(planningPhase.type).toEqual("PLANNING");
    });

    it("should assign the given PhaseState", () => {
      const inProgressPhase = aPhaseWithParams({ state: "IN_PROGRESS" });

      expect(inProgressPhase.state).toEqual("IN_PROGRESS");
    });

    it("should assign the given result", () => {
      const grillResult = { answers: [{ question_id: "is_new", question: "...", answer: "new" }] };
      const phase = aPhaseWithParams({ result: grillResult });

      expect(phase.result).toEqual(grillResult);
    });

    it("should default to GRILLING type, AWAITING_APPROVAL state, and undefined result", () => {
      const defaultPhase = aPhase();

      const expectedPhase = aPhaseWithParams({
        type: "GRILLING",
        state: "AWAITING_APPROVAL",
        result: undefined,
      });

      expect(defaultPhase.type).toEqual(expectedPhase.type);
      expect(defaultPhase.state).toEqual(expectedPhase.state);
      expect(defaultPhase.result).toBeUndefined();
    });
  });

  describe("withResult", () => {
    it("should return a new Phase with the given result", () => {
      const phase = aPhase();
      const grillResult = { schemaVersion: 1, answers: [] };

      const updated = phase.withResult(grillResult);

      expect(updated.result).toEqual(grillResult);
    });

    it("should preserve the original id, type, and state", () => {
      const phase = aPhaseWithParams({ id: GRILLING_PHASE_ID, type: "GRILLING", state: "IN_PROGRESS" });
      const grillResult = { schemaVersion: 1 };

      const updated = phase.withResult(grillResult);

      expect(updated.id).toBe(GRILLING_PHASE_ID);
      expect(updated.type).toEqual("GRILLING");
      expect(updated.state).toEqual("IN_PROGRESS");
    });

    it("should not mutate the original Phase", () => {
      const phase = aPhase();
      const grillResult = { schemaVersion: 1 };

      phase.withResult(grillResult);

      expect(phase.result).toBeUndefined();
    });
  });

  describe("approve preserves result", () => {
    it("should carry the result field through approval", () => {
      const grillResult = { schemaVersion: 1, answers: [] };
      const phase = aPhaseWithParams({ result: grillResult });

      const approved = phase.approve();

      expect(approved.state).toEqual("APPROVED");
      expect(approved.result).toEqual(grillResult);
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