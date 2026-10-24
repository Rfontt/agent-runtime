import { describe, it, expect } from "vitest";
import fc from "fast-check";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import {
  aPhase,
  aPhaseWithParams,
} from "./PhaseTestFixture.ts";

describe("Phase", () => {
  const GRILLING_PHASE_ID = new PhaseId("c3d4e5f6-a7b8-9012-cdef-123456789012");
  const PLANNING_PHASE_ID = new PhaseId("d4e5f6a7-b8c9-0123-defa-234567890123");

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

    it("should default to GRILLING type and AWAITING_APPROVAL state", () => {
      const defaultPhase = aPhase();

      const expectedPhase = aPhaseWithParams({
        type: "GRILLING",
        state: "AWAITING_APPROVAL",
      });

      expect(defaultPhase.type).toEqual(expectedPhase.type);
      expect(defaultPhase.state).toEqual(expectedPhase.state);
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