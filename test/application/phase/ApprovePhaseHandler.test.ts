import { describe, it, expect } from "vitest";
import {
  anApprovePhaseCommand,
  anApprovePhaseHandlerWithInProgressPhase,
  anApprovePhaseHandlerWithApprovedPhase,
  anApprovePhaseHandlerEmpty,
} from "./ApprovePhaseHandlerTestFixture.ts";

describe("ApprovePhaseHandler", () => {
  describe("handle", () => {
    it("should approve the IN_PROGRESS phase", () => {
      const handler = anApprovePhaseHandlerWithInProgressPhase();
      const command = anApprovePhaseCommand();

      const result = handler.handle(command);

      expect(result.previousState).toEqual("IN_PROGRESS");
      expect(result.newState).toEqual("APPROVED");
    });

    it("should persist the workflow with the approved phase", () => {
      const handler = anApprovePhaseHandlerWithInProgressPhase();
      const command = anApprovePhaseCommand();

      const result = handler.handle(command);
      const savedWorkflow = handler.workflowRepository.findById(result.workflowId);

      expect(savedWorkflow).not.toEqual(null);
    });

    it("should throw WORKFLOW_NOT_FOUND when the workflow does not exist", () => {
      const handler = anApprovePhaseHandlerEmpty();
      const command = anApprovePhaseCommand();

      expect(() => handler.handle(command)).toThrow("WORKFLOW_NOT_FOUND");
    });

    it("should throw NO_PHASE_IN_PROGRESS when no phase is in progress", () => {
      const handler = anApprovePhaseHandlerWithApprovedPhase();
      const command = anApprovePhaseCommand();

      expect(() => handler.handle(command)).toThrow("NO_PHASE_IN_PROGRESS");
    });
  });
});