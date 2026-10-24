import { describe, it, expect, beforeAll, afterAll } from "vitest";
import { WorkflowFileRepository } from "../../../src/adapters/repository/WorkflowFileRepository.ts";
import {
  aTempBasePath,
  cleanupTempPath,
  aSavedWorkflow,
  anUnknownWorkflowId,
} from "./WorkflowFileRepositoryTestFixture.ts";

describe("WorkflowFileRepository", () => {
  let basePath: string;

  beforeAll(() => {
    basePath = aTempBasePath();
  });

  afterAll(() => {
    cleanupTempPath(basePath);
  });

  describe("save and findById", () => {
    it("should persist a workflow and retrieve the same aggregate", () => {
      const repository = new WorkflowFileRepository(basePath);
      const workflow = aSavedWorkflow();

      repository.save(workflow);
      const loadedWorkflow = repository.findById(workflow.id);
      const expected = aSavedWorkflow();

      expect(loadedWorkflow).toEqual(expected);
    });
  });

  describe("findById when workflow does not exist", () => {
    it("should return null", () => {
      const repository = new WorkflowFileRepository(basePath);
      const unknownId = anUnknownWorkflowId();

      const result = repository.findById(unknownId);

      expect(result).toEqual(null);
    });
  });
});