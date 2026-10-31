import { describe, it, expect, vi } from "vitest";
import { GetWorkflowHandler } from "../../../../src/application/workflow/query/GetWorkflowHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import {
  aGetWorkflowQuery,
  aGetWorkflowProjection,
  aWorkflowWithGrillingPhase,
} from "./GetWorkflowHandlerTestFixture.ts";

describe("GetWorkflowHandler", () => {
  describe("when the workflow exists", () => {
    it("should return the workflow with its phases", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithGrillingPhase(),
        save: vi.fn(),
      };
      const handler = new GetWorkflowHandler(repository);

      const result = handler.handle(aGetWorkflowQuery());
      const expected = aGetWorkflowProjection();

      expect(result).toEqual(expected);
    });

    it("should load the workflow by its identifier", () => {
      const findById = vi.fn().mockReturnValue(aWorkflowWithGrillingPhase());
      const repository: WorkflowRepository = {
        findById,
        save: vi.fn(),
      };
      const handler = new GetWorkflowHandler(repository);
      const query = aGetWorkflowQuery();

      handler.handle(query);

      expect(findById).toHaveBeenCalledWith(query.workflowId);
    });
  });

  describe("when the workflow does not exist", () => {
    it("should reject with WORKFLOW_NOT_FOUND", () => {
      const repository: WorkflowRepository = {
        findById: () => null,
        save: vi.fn(),
      };
      const handler = new GetWorkflowHandler(repository);

      expect(() => handler.handle(aGetWorkflowQuery())).toThrow("WORKFLOW_NOT_FOUND");
    });
  });
});
