import { describe, it, expect, vi } from "vitest";
import { RejectPhaseHandler } from "../../../../src/application/phase/command/RejectPhaseHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import {
  REJECTION_FEEDBACK,
  aRejectPhaseCommand,
  aRejectPhaseCommandResult,
  aWorkflowWithAwaitingApprovalPhase,
  aWorkflowWithApprovedPhase,
} from "./RejectPhaseHandlerTestFixture.ts";

describe("RejectPhaseHandler", () => {
  describe("when the last phase is awaiting approval", () => {
    it("should reject the current phase with the feedback", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithAwaitingApprovalPhase(),
        save: vi.fn(),
      };
      const handler = new RejectPhaseHandler(repository);
      const command = aRejectPhaseCommand();

      const result = handler.handle(command);
      const expected = aRejectPhaseCommandResult();

      expect(result).toEqual(expected);
    });

    it("should save the workflow after rejecting", () => {
      const save = vi.fn();
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithAwaitingApprovalPhase(),
        save,
      };
      const handler = new RejectPhaseHandler(repository);
      const command = aRejectPhaseCommand();

      handler.handle(command);

      expect(save).toHaveBeenCalledTimes(1);
    });
  });

  describe("when the workflow does not exist", () => {
    it("should reject with WORKFLOW_NOT_FOUND", () => {
      const repository: WorkflowRepository = {
        findById: () => null,
        save: vi.fn(),
      };
      const handler = new RejectPhaseHandler(repository);
      const command = aRejectPhaseCommand();

      expect(() => handler.handle(command)).toThrow("WORKFLOW_NOT_FOUND");
    });
  });

  describe("when the last phase is not awaiting approval", () => {
    it("should reject with NO_PHASE_AWAITING_APPROVAL", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithApprovedPhase(),
        save: vi.fn(),
      };
      const handler = new RejectPhaseHandler(repository);
      const command = aRejectPhaseCommand();

      expect(() => handler.handle(command)).toThrow("NO_PHASE_AWAITING_APPROVAL");
    });
  });

  describe("when the feedback is empty", () => {
    it("should refuse the rejection through the domain rule", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithAwaitingApprovalPhase(),
        save: vi.fn(),
      };
      const handler = new RejectPhaseHandler(repository);
      const command = { ...aRejectPhaseCommand(), feedback: "   " };

      expect(() => handler.handle(command)).toThrow(
        "Cannot reject phase: feedback is required",
      );
    });
  });
});
