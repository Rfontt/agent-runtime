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
    it("should persist a workflow and retrieve it with all phases", () => {
      const repository = new WorkflowFileRepository(basePath);
      const workflow = aSavedWorkflow();

      repository.save(workflow);
      const loadedWorkflow = repository.findById(workflow.id);

      expect(loadedWorkflow).not.toEqual(null);
      expect(loadedWorkflow!.id.equals(workflow.id)).toEqual(true);
      expect(loadedWorkflow!.prompt).toEqual("test prompt");
      expect(loadedWorkflow!.phases).toHaveLength(1);
      expect(loadedWorkflow!.phases[0].id.equals(workflow.phases[0].id)).toEqual(true);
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