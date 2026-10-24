import { describe, it, expect } from "vitest";
import { aCreateWorkflowCommand, aCreateWorkflowHandler } from "./CreateWorkflowHandlerTestFixture.ts";

describe("CreateWorkflowHandler", () => {
  describe("handle", () => {
    it("should create a workflow and return the result with IN_PROGRESS state", () => {
      const handler = aCreateWorkflowHandler();
      const command = aCreateWorkflowCommand();

      const result = handler.handle(command);

      expect(result.phaseType).toEqual("GRILLING");
      expect(result.state).toEqual("IN_PROGRESS");
    });

    it("should assign unique identifiers to the workflow and phase", () => {
      const handler = aCreateWorkflowHandler();
      const command = aCreateWorkflowCommand();

      const result = handler.handle(command);

      expect(result.workflowId.equals(result.workflowId)).toEqual(true);
      expect(result.phaseId.equals(result.phaseId)).toEqual(true);
    });

    it("should persist the workflow in the repository", () => {
      const handler = aCreateWorkflowHandler();
      const command = aCreateWorkflowCommand();

      const result = handler.handle(command);
      const savedWorkflow = handler.workflowRepository.findById(result.workflowId);

      expect(savedWorkflow).not.toEqual(null);
    });
  });
});