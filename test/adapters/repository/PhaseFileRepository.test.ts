import { describe, it, expect, beforeAll, afterAll } from "vitest";
import { PhaseFileRepository } from "../../../src/adapters/repository/PhaseFileRepository.ts";
import { WorkflowFileRepository } from "../../../src/adapters/repository/WorkflowFileRepository.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import {
  aTempBasePath,
  cleanupTempPath,
  aWorkflowWithGrillingPhase,
  aWorkflowWithApprovedGrillingPhase,
  anUpdatedWorkflowWithPlanningPhase,
  anExistingWorkflowId,
  aGrillingPhaseId,
  validPhasesMatchFlag,
  aSetResultRequest,
  anUnknownPhaseSetResultRequest,
  anUpdatedWorkflowWithResultPhase,
  aPhaseResult,
} from "./PhaseFileRepositoryTestFixture.ts";

describe("PhaseFileRepository", () => {
  let basePath: string;

  beforeAll(() => {
    basePath = aTempBasePath();
    const repository = new WorkflowFileRepository(basePath);
    repository.save(aWorkflowWithGrillingPhase());
  });

  afterAll(() => {
    cleanupTempPath(basePath);
  });

  describe("changePhase with a valid transition", () => {
    it("should update the phase type in the persisted workflow", () => {
      const repository = new PhaseFileRepository(basePath, validPhasesMatchFlag());
      const workflowId = anExistingWorkflowId();
      const phaseId = aGrillingPhaseId();

      repository.changePhase({ id: phaseId, workflowId, from: "GRILLING", to: "PLANNING" });

      const savedWorkflow = repository.workflowRepository.findById(workflowId);
      const expected = anUpdatedWorkflowWithPlanningPhase();

      expect(savedWorkflow).toEqual(expected);
    });
  });

  describe("changePhase with an invalid transition", () => {
    it("should throw INVALID_PHASE_TRANSITION", () => {
      const repository = new PhaseFileRepository(basePath, validPhasesMatchFlag());
      const workflowId = anExistingWorkflowId();
      const phaseId = aGrillingPhaseId();

      expect(() =>
        repository.changePhase({ id: phaseId, workflowId, from: "GRILLING", to: "REVIEWING" }),
      ).toThrow("INVALID_PHASE_TRANSITION");
    });
  });

  describe("changePhase when workflow does not exist", () => {
    it("should throw when the workflow file is not found", () => {
      const repository = new PhaseFileRepository(basePath, validPhasesMatchFlag());
      const unknownWorkflowId = new WorkflowId("f9e8d7c6-b5a4-3210-fedc-ba9876543210");
      const phaseId = aGrillingPhaseId();

      expect(() =>
        repository.changePhase({
          id: phaseId,
          workflowId: unknownWorkflowId,
          from: "GRILLING",
          to: "PLANNING",
        }),
      ).toThrow();
    });
  });

  describe("setResult on an existing phase", () => {
    it("should store the result payload and move the phase to awaiting approval", () => {
      const repository = new PhaseFileRepository(basePath, validPhasesMatchFlag());
      new WorkflowFileRepository(basePath).save(aWorkflowWithGrillingPhase());
      const request = aSetResultRequest();

      repository.setResult(request);

      const savedWorkflow = repository.workflowRepository.findById(anExistingWorkflowId());
      const expected = anUpdatedWorkflowWithResultPhase();

      expect(savedWorkflow).toEqual(expected);
    });

    it("should return the phase, the workflow and its state", () => {
      const repository = new PhaseFileRepository(basePath, validPhasesMatchFlag());
      new WorkflowFileRepository(basePath).save(aWorkflowWithGrillingPhase());
      const request = aSetResultRequest();

      const result = repository.setResult(request);
      const expected = aPhaseResult();

      expect(result).toEqual(expected);
    });
  });

  describe("setResult when the phase is not in progress", () => {
    it("should throw instead of rewriting a concluded result", () => {
      const repository = new PhaseFileRepository(basePath, validPhasesMatchFlag());
      new WorkflowFileRepository(basePath).save(aWorkflowWithApprovedGrillingPhase());
      const request = aSetResultRequest();

      expect(() => repository.setResult(request)).toThrow(
        "Cannot set result: phase is not in progress",
      );
    });
  });

  describe("setResult when the phase does not exist", () => {
    it("should throw PHASE_NOT_FOUND", () => {
      const repository = new PhaseFileRepository(basePath, validPhasesMatchFlag());
      new WorkflowFileRepository(basePath).save(aWorkflowWithGrillingPhase());
      const request = anUnknownPhaseSetResultRequest();

      expect(() => repository.setResult(request)).toThrow("PHASE_NOT_FOUND");
    });
  });
});