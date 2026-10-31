import { describe, it, expect, vi } from "vitest";
import { StartWorkflowHandler } from "../../../../src/application/workflow/command/StartWorkflowHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import { aStartWorkflowCommand, aStartWorkflowCommandResult } from "./StartWorkflowHandlerTestFixture.ts";

const WORKFLOW_UUID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";
const PHASE_UUID = "b2c3d4e5-f6a7-4901-bcde-f12345678901";

describe("StartWorkflowHandler", () => {
  describe("when a prompt is provided", () => {
    it("should start a new workflow with the initial GRILLING phase", () => {
      vi.spyOn(crypto, "randomUUID")
        .mockReturnValueOnce(WORKFLOW_UUID)
        .mockReturnValueOnce(PHASE_UUID);
      const repository: WorkflowRepository = {
        save: vi.fn(),
        findById: vi.fn(),
      };
      const handler = new StartWorkflowHandler(repository);
      const command = aStartWorkflowCommand();

      const result = handler.handle(command);
      const expected = aStartWorkflowCommandResult();

      expect(result).toEqual(expected);
    });

    it("should save the started workflow", () => {
      const save = vi.fn();
      const repository: WorkflowRepository = {
        save,
        findById: vi.fn(),
      };
      const handler = new StartWorkflowHandler(repository);
      const command = aStartWorkflowCommand();

      handler.handle(command);

      expect(save).toHaveBeenCalledTimes(1);
    });
  });
});