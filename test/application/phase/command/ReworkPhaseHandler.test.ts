import { describe, it, expect, vi } from "vitest";
import { ReworkPhaseHandler } from "../../../../src/application/phase/command/ReworkPhaseHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import {
  aReworkPhaseCommand,
  aReworkPhaseCommandResult,
  aWorkflowWithReprovedPhase,
  aWorkflowWithApprovedPhase,
} from "./ReworkPhaseHandlerTestFixture.ts";

describe("ReworkPhaseHandler", () => {
  describe("when the last phase is reproved", () => {
    it("should rework the phase and save the workflow", () => {
      const save = vi.fn();
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithReprovedPhase(),
        save,
      };
      const handler = new ReworkPhaseHandler(repository);
      const command = aReworkPhaseCommand();

      const result = handler.handle(command);
      const expected = aReworkPhaseCommandResult();

      expect(result).toEqual(expected);
      expect(save).toHaveBeenCalledTimes(1);
    });
  });

  describe("when the workflow does not exist", () => {
    it("should reject with WORKFLOW_NOT_FOUND", () => {
      const repository: WorkflowRepository = {
        findById: () => null,
        save: vi.fn(),
      };
      const handler = new ReworkPhaseHandler(repository);
      const command = aReworkPhaseCommand();

      expect(() => handler.handle(command)).toThrow("WORKFLOW_NOT_FOUND");
    });
  });

  describe("when the last phase is not reproved", () => {
    it("should reject with NO_PHASE_REPROVED", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithApprovedPhase(),
        save: vi.fn(),
      };
      const handler = new ReworkPhaseHandler(repository);
      const command = aReworkPhaseCommand();

      expect(() => handler.handle(command)).toThrow("NO_PHASE_REPROVED");
    });
  });
});