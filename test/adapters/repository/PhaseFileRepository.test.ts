import { describe, it, expect, beforeAll, afterAll } from "vitest";
import { PhaseFileRepository } from "../../../src/adapters/repository/PhaseFileRepository.ts";
import { WorkflowFileRepository } from "../../../src/adapters/repository/WorkflowFileRepository.ts";
import {
  aTempBasePath,
  cleanupTempPath,
  aWorkflowWithGrillingPhase,
  anExistingWorkflowId,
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

  describe("setResult on an existing phase", () => {
    it("should store the result payload on the addressed phase", () => {
      const repository = new PhaseFileRepository(basePath);
      new WorkflowFileRepository(basePath).save(aWorkflowWithGrillingPhase());
      const request = aSetResultRequest();

      repository.setResult(request);

      const savedWorkflow = repository.workflowRepository.findById(anExistingWorkflowId());
      const expected = anUpdatedWorkflowWithResultPhase();

      expect(savedWorkflow).toEqual(expected);
    });

    it("should return the phase, the workflow and its state", () => {
      const repository = new PhaseFileRepository(basePath);
      new WorkflowFileRepository(basePath).save(aWorkflowWithGrillingPhase());
      const request = aSetResultRequest();

      const result = repository.setResult(request);
      const expected = aPhaseResult();

      expect(result).toEqual(expected);
    });
  });

  describe("setResult when the phase does not exist", () => {
    it("should throw PHASE_NOT_FOUND", () => {
      const repository = new PhaseFileRepository(basePath);
      new WorkflowFileRepository(basePath).save(aWorkflowWithGrillingPhase());
      const request = anUnknownPhaseSetResultRequest();

      expect(() => repository.setResult(request)).toThrow("PHASE_NOT_FOUND");
    });
  });
});
