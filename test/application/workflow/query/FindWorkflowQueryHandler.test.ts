import { describe, it, expect, vi } from "vitest";
import { FindWorkflowQueryHandler } from "../../../../src/application/workflow/query/FindWorkflowQueryHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import {
  aFindWorkflowProjection,
  aFindWorkflowProjectionForReprovedPhase,
  aFindWorkflowProjectionForUntouchedPhase,
  aFindWorkflowQuery,
  aWorkflowWithGrillingPhase,
  aWorkflowWithInProgressPhase,
  aWorkflowWithReprovedPhase,
} from "./FindWorkflowQueryHandlerTestFixture.ts";

describe("FindWorkflowQueryHandler", () => {
  describe("when the workflow exists", () => {
    it("should return the workflow with its phases", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithGrillingPhase(),
        save: vi.fn(),
      };
      const handler = new FindWorkflowQueryHandler(repository);

      const result = handler.handle(aFindWorkflowQuery());
      const expected = aFindWorkflowProjection();

      expect(result).toEqual(expected);
    });

    it("should load the workflow by its identifier", () => {
      const findById = vi.fn().mockReturnValue(aWorkflowWithGrillingPhase());
      const repository: WorkflowRepository = {
        findById,
        save: vi.fn(),
      };
      const handler = new FindWorkflowQueryHandler(repository);
      const query = aFindWorkflowQuery();

      handler.handle(query);

      expect(findById).toHaveBeenCalledWith(query.workflowId);
    });
  });

  describe("when a phase was reproved", () => {
    it("should return the phase with its rejection feedback", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithReprovedPhase(),
        save: vi.fn(),
      };
      const handler = new FindWorkflowQueryHandler(repository);

      const result = handler.handle(aFindWorkflowQuery());
      const expected = aFindWorkflowProjectionForReprovedPhase();

      expect(result).toEqual(expected);
    });
  });

  describe("when a phase was never rejected", () => {
    it("should return the phase without feedback", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithInProgressPhase(),
        save: vi.fn(),
      };
      const handler = new FindWorkflowQueryHandler(repository);

      const result = handler.handle(aFindWorkflowQuery());
      const expected = aFindWorkflowProjectionForUntouchedPhase();

      expect(result).toEqual(expected);
    });
  });

  describe("when the workflow does not exist", () => {
    it("should reject with WORKFLOW_NOT_FOUND", () => {
      const repository: WorkflowRepository = {
        findById: () => null,
        save: vi.fn(),
      };
      const handler = new FindWorkflowQueryHandler(repository);

      expect(() => handler.handle(aFindWorkflowQuery())).toThrow("WORKFLOW_NOT_FOUND");
    });
  });
});
