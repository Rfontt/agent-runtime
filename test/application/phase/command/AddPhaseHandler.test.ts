import { describe, it, expect, vi } from "vitest";
import { AddPhaseHandler } from "../../../../src/application/phase/command/AddPhaseHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import {
  EXISTING_WORKFLOW_ID,
  anAddPhaseCommand,
  anAddPhaseCommandResult,
  aWorkflowInProgress,
} from "./AddPhaseHandlerTestFixture.ts";

const PHASE_UUID = "d4e5f6a7-b8c9-4012-defa-234567890123";

describe("AddPhaseHandler", () => {
  describe("when the workflow exists", () => {
    it("should add a new phase to the existing workflow", () => {
      vi.spyOn(crypto, "randomUUID").mockReturnValue(PHASE_UUID);
      const repository: WorkflowRepository = {
        findById: () => aWorkflowInProgress(),
        save: vi.fn(),
      };
      const handler = new AddPhaseHandler(repository);
      const command = anAddPhaseCommand();

      const result = handler.handle(command);
      const expected = anAddPhaseCommandResult();

      expect(result).toEqual(expected);
    });

    it("should load the workflow before adding a phase", () => {
      const findById = vi.fn().mockReturnValue(aWorkflowInProgress());
      const repository: WorkflowRepository = {
        findById,
        save: vi.fn(),
      };
      const handler = new AddPhaseHandler(repository);
      const command = anAddPhaseCommand();

      handler.handle(command);

      expect(findById).toHaveBeenCalledWith(command.workflowId);
    });

    it("should save the workflow after adding a phase", () => {
      const save = vi.fn();
      const repository: WorkflowRepository = {
        findById: () => aWorkflowInProgress(),
        save,
      };
      const handler = new AddPhaseHandler(repository);
      const command = anAddPhaseCommand();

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
      const handler = new AddPhaseHandler(repository);
      const command = anAddPhaseCommand();

      expect(() => handler.handle(command)).toThrow("WORKFLOW_NOT_FOUND");
    });
  });
});