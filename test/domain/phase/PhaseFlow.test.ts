import { describe, it, expect } from "vitest";
import { canTransition, nextPhaseType } from "../../../src/domain/phase/PhaseFlow.ts";
import {
  GRILLING_PHASE_TYPE,
  PLANNING_PHASE_TYPE,
  IMPLEMENTING_PHASE_TYPE,
  RETIRED_REVIEWING_PHASE_TYPE,
  NEXT_TYPE_AFTER_GRILLING,
  NEXT_TYPE_AFTER_PLANNING,
  NO_NEXT_TYPE,
} from "./PhaseFlowTestFixture.ts";

describe("PhaseFlow", () => {
  describe("nextPhaseType", () => {
    it("should derive PLANNING after GRILLING", () => {
      expect(nextPhaseType(GRILLING_PHASE_TYPE)).toEqual(NEXT_TYPE_AFTER_GRILLING);
    });

    it("should derive IMPLEMENTING after PLANNING", () => {
      expect(nextPhaseType(PLANNING_PHASE_TYPE)).toEqual(NEXT_TYPE_AFTER_PLANNING);
    });

    it("should return no next type for the terminal IMPLEMENTING phase", () => {
      expect(nextPhaseType(IMPLEMENTING_PHASE_TYPE)).toEqual(NO_NEXT_TYPE);
    });
  });

  describe("canTransition", () => {
    it("should allow GRILLING to transition to PLANNING", () => {
      expect(canTransition(GRILLING_PHASE_TYPE, PLANNING_PHASE_TYPE)).toEqual(true);
    });

    it("should allow PLANNING to transition to IMPLEMENTING", () => {
      expect(canTransition(PLANNING_PHASE_TYPE, IMPLEMENTING_PHASE_TYPE)).toEqual(true);
    });

    it("should reject GRILLING to transition directly to IMPLEMENTING", () => {
      expect(canTransition(GRILLING_PHASE_TYPE, IMPLEMENTING_PHASE_TYPE)).toEqual(false);
    });

    it("should reject PLANNING to transition back to GRILLING", () => {
      expect(canTransition(PLANNING_PHASE_TYPE, GRILLING_PHASE_TYPE)).toEqual(false);
    });

    it("should reject a phase after the terminal IMPLEMENTING phase", () => {
      expect(canTransition(IMPLEMENTING_PHASE_TYPE, GRILLING_PHASE_TYPE)).toEqual(false);
    });

    it("should reject the retired PLANNING to REVIEWING transition", () => {
      expect(canTransition(PLANNING_PHASE_TYPE, RETIRED_REVIEWING_PHASE_TYPE)).toEqual(false);
    });
  });
});