import { describe, it, expect, beforeAll, afterAll, afterEach, vi } from "vitest";
import { WorkflowFileRepository } from "../../../src/adapters/repository/WorkflowFileRepository.ts";
import {
  aTempBasePath,
  cleanupTempPath,
  aWorkflowWithCompletedPhase,
  aWorkflowWithInProgressPhase,
  anUnknownWorkflowArgs,
  PHASE_UUID,
  WORKFLOW_UUID,
  aPhaseCreateRequest,
  aWorkflowCreateRequest,
  aPhaseCreateSuccessResponse,
  aWorkflowNotFoundErrorResponse,
  aPhaseNotConcludedErrorResponse,
  aWorkflowCreateSuccessResponse,
  anUnknownPhaseSetResultArgs,
  aPhaseSetResultRequest,
  aPhaseSetResultSuccessResponse,
  aPhaseNotFoundErrorResponse,
  makeHandleMessage,
} from "./mcp-toolsTestFixture.ts";

describe("MCP tools", () => {
  let basePath: string;
  let handleMessage: ReturnType<typeof makeHandleMessage>;

  beforeAll(() => {
    basePath = aTempBasePath();
    handleMessage = makeHandleMessage(basePath);
  });

  afterAll(() => {
    cleanupTempPath(basePath);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe("phase.create", () => {
    it("should add the phase and return the result when the workflow exists and the last phase is concluded", async () => {
      vi.spyOn(crypto, "randomUUID").mockReturnValue(PHASE_UUID);
      new WorkflowFileRepository(basePath).save(aWorkflowWithCompletedPhase());

      const response = await handleMessage(aPhaseCreateRequest());

      expect(response).toEqual(aPhaseCreateSuccessResponse());
    });

    it("should return WORKFLOW_NOT_FOUND when the workflow does not exist", async () => {
      const response = await handleMessage(
        aPhaseCreateRequest({ id: 2, args: anUnknownWorkflowArgs() }),
      );

      expect(response).toEqual(aWorkflowNotFoundErrorResponse());
    });

    it("should return an error when the last phase is not concluded", async () => {
      new WorkflowFileRepository(basePath).save(aWorkflowWithInProgressPhase());

      const response = await handleMessage(aPhaseCreateRequest({ id: 3 }));

      expect(response).toEqual(aPhaseNotConcludedErrorResponse());
    });
  });

  describe("phase.setResult", () => {
    it("should store the result payload and return the phase state", async () => {
      new WorkflowFileRepository(basePath).save(aWorkflowWithInProgressPhase());

      const response = await handleMessage(aPhaseSetResultRequest());

      expect(response).toEqual(aPhaseSetResultSuccessResponse());
    });

    it("should return PHASE_NOT_FOUND when the phase does not exist", async () => {
      new WorkflowFileRepository(basePath).save(aWorkflowWithInProgressPhase());

      const response = await handleMessage(
        aPhaseSetResultRequest({ id: 6, args: anUnknownPhaseSetResultArgs() }),
      );

      expect(response).toEqual(aPhaseNotFoundErrorResponse());
    });
  });

  describe("workflow.create", () => {
    it("should create a new workflow with a GRILLING phase when a valid prompt is provided", async () => {
      vi.spyOn(crypto, "randomUUID")
        .mockReturnValueOnce(WORKFLOW_UUID)
        .mockReturnValueOnce(PHASE_UUID);

      const response = await handleMessage(aWorkflowCreateRequest());

      expect(response).toEqual(aWorkflowCreateSuccessResponse());
    });
  });
});