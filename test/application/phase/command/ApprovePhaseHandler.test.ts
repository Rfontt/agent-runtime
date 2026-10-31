import { describe, it, expect, vi } from "vitest";
import { ApprovePhaseHandler } from "../../../../src/application/phase/command/ApprovePhaseHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import {
  anApprovePhaseCommand,
  anApprovePhaseCommandResult,
  aWorkflowWithAwaitingApprovalPhase,
  aWorkflowWithApprovedPhase,
} from "./ApprovePhaseHandlerTestFixture.ts";

describe("ApprovePhaseHandler", () => {
  describe("when the last phase is awaiting approval", () => {
    it("should approve the current phase", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithAwaitingApprovalPhase(),
        save: vi.fn(),
      };
      const handler = new ApprovePhaseHandler(repository);
      const command = anApprovePhaseCommand();

      const result = handler.handle(command);
      const expected = anApprovePhaseCommandResult();

      expect(result).toEqual(expected);
    });

    it("should load the workflow before approving", () => {
      const findById = vi.fn().mockReturnValue(aWorkflowWithAwaitingApprovalPhase());
      const repository: WorkflowRepository = {
        findById,
        save: vi.fn(),
      };
      const handler = new ApprovePhaseHandler(repository);
      const command = anApprovePhaseCommand();

      handler.handle(command);

      expect(findById).toHaveBeenCalledWith(command.workflowId);
    });

    it("should save the workflow after approving", () => {
      const save = vi.fn();
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithAwaitingApprovalPhase(),
        save,
      };
      const handler = new ApprovePhaseHandler(repository);
      const command = anApprovePhaseCommand();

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
      const handler = new ApprovePhaseHandler(repository);
      const command = anApprovePhaseCommand();

      expect(() => handler.handle(command)).toThrow("WORKFLOW_NOT_FOUND");
    });
  });

  describe("when the last phase is not awaiting approval", () => {
    it("should reject with NO_PHASE_AWAITING_APPROVAL", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithApprovedPhase(),
        save: vi.fn(),
      };
      const handler = new ApprovePhaseHandler(repository);
      const command = anApprovePhaseCommand();

      expect(() => handler.handle(command)).toThrow("NO_PHASE_AWAITING_APPROVAL");
    });
  });
});
