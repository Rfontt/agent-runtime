import { describe, it, expect } from "vitest";
import {
  anAddPhaseCommand,
  anAddPhaseHandlerWithWorkflow,
  anAddPhaseHandlerEmpty,
} from "./AddPhaseHandlerTestFixture.ts";

describe("AddPhaseHandler", () => {
  describe("handle", () => {
    it("should add a new phase to an existing workflow", () => {
      const handler = anAddPhaseHandlerWithWorkflow();
      const command = anAddPhaseCommand();

      const result = handler.handle(command);

      expect(result.phaseType).toEqual("PLANNING");
      expect(result.state).toEqual("IN_PROGRESS");
    });

    it("should persist the updated workflow after adding the phase", () => {
      const handler = anAddPhaseHandlerWithWorkflow();
      const command = anAddPhaseCommand();

      const result = handler.handle(command);
      const savedWorkflow = handler.workflowRepository.findById(result.workflowId);

      expect(savedWorkflow).not.toEqual(null);
    });

    it("should throw WORKFLOW_NOT_FOUND when the workflow does not exist", () => {
      const handler = anAddPhaseHandlerEmpty();
      const command = anAddPhaseCommand();

      expect(() => handler.handle(command)).toThrow("WORKFLOW_NOT_FOUND");
    });
  });
});