import { describe, it, expect, vi, afterEach } from "vitest";
import { AdvancePhaseHandler } from "../../../../src/application/phase/command/AdvancePhaseHandler.ts";
import type { WorkflowRepository } from "../../../../src/domain/workflow/WorkflowRepository.ts";
import {
  NEW_PHASE_UUID,
  anAdvancePhaseCommand,
  anAdvancePhaseCommandResult,
  anAdvancePhaseToImplementingCommandResult,
  aWorkflowWithApprovedGrilling,
  aWorkflowWithCompletedGrilling,
  aWorkflowWithApprovedGrillingAndPlanning,
  aWorkflowWithGrillingInProgress,
  aWorkflowWithApprovedImplementing,
  aWorkflowWithoutPhases,
  aWorkflowSavedWithPlanningInProgress,
} from "./AdvancePhaseHandlerTestFixture.ts";

describe("AdvancePhaseHandler", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe("when the last phase is approved", () => {
    it("should create the next phase of the flow in progress", () => {
      vi.spyOn(crypto, "randomUUID").mockReturnValue(NEW_PHASE_UUID);
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithApprovedGrilling(),
        save: vi.fn(),
      };
      const handler = new AdvancePhaseHandler(repository);

      const result = handler.handle(anAdvancePhaseCommand());

      expect(result).toEqual(anAdvancePhaseCommandResult());
    });

    it("should save the workflow with the new phase inside", () => {
      vi.spyOn(crypto, "randomUUID").mockReturnValue(NEW_PHASE_UUID);
      const save = vi.fn();
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithApprovedGrilling(),
        save,
      };
      const handler = new AdvancePhaseHandler(repository);

      handler.handle(anAdvancePhaseCommand());

      expect(save).toHaveBeenCalledWith(aWorkflowSavedWithPlanningInProgress());
    });
  });

  describe("when the last phase is completed", () => {
    it("should create the next phase of the flow in progress", () => {
      vi.spyOn(crypto, "randomUUID").mockReturnValue(NEW_PHASE_UUID);
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithCompletedGrilling(),
        save: vi.fn(),
      };
      const handler = new AdvancePhaseHandler(repository);

      const result = handler.handle(anAdvancePhaseCommand());

      expect(result).toEqual(anAdvancePhaseCommandResult());
    });
  });

  describe("when the last phase is an approved PLANNING", () => {
    it("should derive IMPLEMENTING as the next phase type", () => {
      vi.spyOn(crypto, "randomUUID").mockReturnValue(NEW_PHASE_UUID);
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithApprovedGrillingAndPlanning(),
        save: vi.fn(),
      };
      const handler = new AdvancePhaseHandler(repository);

      const result = handler.handle(anAdvancePhaseCommand());

      expect(result).toEqual(anAdvancePhaseToImplementingCommandResult());
    });
  });

  describe("when the workflow does not exist", () => {
    it("should reject with WORKFLOW_NOT_FOUND", () => {
      const repository: WorkflowRepository = {
        findById: () => null,
        save: vi.fn(),
      };
      const handler = new AdvancePhaseHandler(repository);

      expect(() => handler.handle(anAdvancePhaseCommand())).toThrow("WORKFLOW_NOT_FOUND");
    });
  });

  describe("when the workflow has no phase", () => {
    it("should reject with NO_PHASE_TO_ADVANCE", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithoutPhases(),
        save: vi.fn(),
      };
      const handler = new AdvancePhaseHandler(repository);

      expect(() => handler.handle(anAdvancePhaseCommand())).toThrow("NO_PHASE_TO_ADVANCE");
    });
  });

  describe("when the last phase is still in progress", () => {
    it("should reject with PHASE_NOT_CONCLUDED", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithGrillingInProgress(),
        save: vi.fn(),
      };
      const handler = new AdvancePhaseHandler(repository);

      expect(() => handler.handle(anAdvancePhaseCommand())).toThrow("PHASE_NOT_CONCLUDED");
    });
  });

  describe("when the last phase is terminal", () => {
    it("should reject with NO_NEXT_PHASE", () => {
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithApprovedImplementing(),
        save: vi.fn(),
      };
      const handler = new AdvancePhaseHandler(repository);

      expect(() => handler.handle(anAdvancePhaseCommand())).toThrow("NO_NEXT_PHASE");
    });

    it("should not save the workflow", () => {
      const save = vi.fn();
      const repository: WorkflowRepository = {
        findById: () => aWorkflowWithApprovedImplementing(),
        save,
      };
      const handler = new AdvancePhaseHandler(repository);

      expect(() => handler.handle(anAdvancePhaseCommand())).toThrow("NO_NEXT_PHASE");
      expect(save).toHaveBeenCalledTimes(0);
    });
  });
});