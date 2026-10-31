import { describe, it, expect, vi } from "vitest";
import { FindPhaseQueryHandler } from "../../../../src/application/phase/query/FindPhaseQueryHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import {
  aFindPhaseQuery,
  aFindPhaseProjection,
  aWorkflowWithGrillingPhase,
  anUnknownPhaseQuery,
} from "./FindPhaseQueryHandlerTestFixture.ts";

describe("FindPhaseQueryHandler", () => {
  describe("when the phase exists", () => {
    it("should return the phase with its state and result", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithGrillingPhase(),
        save: vi.fn(),
      };
      const handler = new FindPhaseQueryHandler(repository);

      const result = handler.handle(aFindPhaseQuery());
      const expected = aFindPhaseProjection();

      expect(result).toEqual(expected);
    });
  });

  describe("when the workflow does not exist", () => {
    it("should reject with WORKFLOW_NOT_FOUND", () => {
      const repository: WorkflowRepository = {
        findById: () => null,
        save: vi.fn(),
      };
      const handler = new FindPhaseQueryHandler(repository);

      expect(() => handler.handle(aFindPhaseQuery())).toThrow("WORKFLOW_NOT_FOUND");
    });
  });

  describe("when the phase does not exist", () => {
    it("should reject with PHASE_NOT_FOUND", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithGrillingPhase(),
        save: vi.fn(),
      };
      const handler = new FindPhaseQueryHandler(repository);

      expect(() => handler.handle(anUnknownPhaseQuery())).toThrow("PHASE_NOT_FOUND");
    });
  });
});
