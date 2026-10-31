import { describe, it, expect, vi } from "vitest";
import { GetPhaseHandler } from "../../../../src/application/phase/query/GetPhaseHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import {
  aGetPhaseQuery,
  aGetPhaseProjection,
  aWorkflowWithGrillingPhase,
  anUnknownPhaseQuery,
} from "./GetPhaseHandlerTestFixture.ts";

describe("GetPhaseHandler", () => {
  describe("when the phase exists", () => {
    it("should return the phase with its state and result", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithGrillingPhase(),
        save: vi.fn(),
      };
      const handler = new GetPhaseHandler(repository);

      const result = handler.handle(aGetPhaseQuery());
      const expected = aGetPhaseProjection();

      expect(result).toEqual(expected);
    });
  });

  describe("when the workflow does not exist", () => {
    it("should reject with WORKFLOW_NOT_FOUND", () => {
      const repository: WorkflowRepository = {
        findById: () => null,
        save: vi.fn(),
      };
      const handler = new GetPhaseHandler(repository);

      expect(() => handler.handle(aGetPhaseQuery())).toThrow("WORKFLOW_NOT_FOUND");
    });
  });

  describe("when the phase does not exist", () => {
    it("should reject with PHASE_NOT_FOUND", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithGrillingPhase(),
        save: vi.fn(),
      };
      const handler = new GetPhaseHandler(repository);

      expect(() => handler.handle(anUnknownPhaseQuery())).toThrow("PHASE_NOT_FOUND");
    });
  });
});
