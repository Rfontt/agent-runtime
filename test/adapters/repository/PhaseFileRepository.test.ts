import { describe, it, expect, beforeAll, afterAll } from "vitest";
import { PhaseFileRepository } from "../../../src/adapters/repository/PhaseFileRepository.ts";
import { WorkflowFileRepository } from "../../../src/adapters/repository/WorkflowFileRepository.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import {
  aTempBasePath,
  cleanupTempPath,
  aWorkflowWithGrillingPhase,
  anUpdatedWorkflowWithPlanningPhase,
  anExistingWorkflowId,
  aGrillingPhaseId,
  validPhasesMatchFlag,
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

      repository.changePhase(phaseId, workflowId, "GRILLING", "PLANNING");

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
        repository.changePhase(phaseId, workflowId, "GRILLING", "REVIEWING"),
      ).toThrow("INVALID_PHASE_TRANSITION");
    });
  });

  describe("changePhase when workflow does not exist", () => {
    it("should throw when the workflow file is not found", () => {
      const repository = new PhaseFileRepository(basePath, validPhasesMatchFlag());
      const unknownWorkflowId = new WorkflowId("f9e8d7c6-b5a4-3210-fedc-ba9876543210");
      const phaseId = aGrillingPhaseId();

      expect(() =>
        repository.changePhase(phaseId, unknownWorkflowId, "GRILLING", "PLANNING"),
      ).toThrow();
    });
  });
});