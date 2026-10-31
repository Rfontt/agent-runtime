import { describe, it, expect, vi } from "vitest";
import { CreateWorkflowHandler } from "../../../../src/application/workflow/command/CreateWorkflowHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import { aCreateWorkflowCommand, aCreateWorkflowResult } from "./CreateWorkflowHandlerTestFixture.ts";

const WORKFLOW_UUID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";
const PHASE_UUID = "b2c3d4e5-f6a7-4901-bcde-f12345678901";

describe("CreateWorkflowHandler", () => {
  describe("when a prompt is provided", () => {
    it("should start a new workflow with the initial GRILLING phase", () => {
      vi.spyOn(crypto, "randomUUID")
        .mockReturnValueOnce(WORKFLOW_UUID)
        .mockReturnValueOnce(PHASE_UUID);
      const repository: WorkflowRepository = {
        save: vi.fn(),
        findById: vi.fn(),
      };
      const handler = new CreateWorkflowHandler(repository);
      const command = aCreateWorkflowCommand();

      const result = handler.handle(command);
      const expected = aCreateWorkflowResult();

      expect(result).toEqual(expected);
    });

    it("should save the started workflow", () => {
      const save = vi.fn();
      const repository: WorkflowRepository = {
        save,
        findById: vi.fn(),
      };
      const handler = new CreateWorkflowHandler(repository);
      const command = aCreateWorkflowCommand();

      handler.handle(command);

      expect(save).toHaveBeenCalledTimes(1);
    });
  });
});