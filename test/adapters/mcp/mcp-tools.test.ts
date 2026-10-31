import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { buildMessageHandler } from "../../../src/adapters/mcp/mcp-server.ts";
import { MCP_TOOLS } from "../../../src/adapters/mcp/McpTools.ts";
import { createToolDispatch } from "../../../src/adapters/mcp/tools/ToolDispatch.ts";
import {
  aToolHandlers,
  aValidPhaseCreateArgs,
  aPhaseCreateRequest,
  aPhaseCreateSuccessResponse,
  anAddPhaseCommand,
  aWorkflowNotFoundErrorResponse,
  aPhaseNotConcludedErrorResponse,
  aPhaseSetResultRequest,
  aPhaseSetResultSuccessResponse,
  aSetPhaseResultCommand,
  aPhaseNotFoundErrorResponse,
  aPhaseApproveRequest,
  aPhaseApproveSuccessResponse,
  aPhaseRejectRequest,
  aPhaseRejectSuccessResponse,
  aNoPhaseAwaitingApprovalErrorResponse,
  anApprovePhaseCommand,
  aRejectPhaseCommand,
  aWorkflowCreateRequest,
  aWorkflowCreateSuccessResponse,
  aCreateWorkflowCommand,
  aWorkflowGetRequest,
  aWorkflowGetSuccessResponse,
  aPhaseGetRequest,
  aPhaseGetSuccessResponse,
  aGetWorkflowQuery,
  aGetPhaseQuery,
  anUnknownToolResult,
} from "./mcp-toolsTestFixture.ts";
import type { MockedToolHandlers } from "./mcp-toolsTestFixture.ts";

describe("MCP tools", () => {
  let handlers: MockedToolHandlers;
  let handleMessage: ReturnType<typeof buildMessageHandler>;

  beforeEach(() => {
    handlers = aToolHandlers();
    handleMessage = buildMessageHandler(MCP_TOOLS, createToolDispatch(handlers));
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe("phase.create", () => {
    it("should return the created phase", async () => {
      const response = await handleMessage(aPhaseCreateRequest());

      expect(response).toEqual(aPhaseCreateSuccessResponse());
    });

    it("should hand the workflow and the phase type to the handler", async () => {
      await handleMessage(aPhaseCreateRequest());

      expect(handlers.addPhase.handle).toHaveBeenCalledWith(anAddPhaseCommand());
    });

    it("should return WORKFLOW_NOT_FOUND when the workflow does not exist", async () => {
      handlers.addPhase.handle.mockImplementation(() => {
        throw new Error("WORKFLOW_NOT_FOUND");
      });

      const response = await handleMessage(aPhaseCreateRequest({ id: 2 }));

      expect(response).toEqual(aWorkflowNotFoundErrorResponse());
    });

    it("should return an error when the last phase is not concluded", async () => {
      handlers.addPhase.handle.mockImplementation(() => {
        throw new Error("Cannot add phase: last phase is not concluded");
      });

      const response = await handleMessage(aPhaseCreateRequest({ id: 3 }));

      expect(response).toEqual(aPhaseNotConcludedErrorResponse());
    });
  });

  describe("phase.get", () => {
    it("should return the phase with its state", async () => {
      const response = await handleMessage(aPhaseGetRequest());

      expect(response).toEqual(aPhaseGetSuccessResponse());
    });

    it("should hand the workflow and the phase to the handler", async () => {
      await handleMessage(aPhaseGetRequest());

      expect(handlers.getPhase.handle).toHaveBeenCalledWith(aGetPhaseQuery());
    });
  });

  describe("phase.approve", () => {
    it("should return the phase and its new state", async () => {
      const response = await handleMessage(aPhaseApproveRequest());

      expect(response).toEqual(aPhaseApproveSuccessResponse());
    });

    it("should hand the workflow to the handler", async () => {
      await handleMessage(aPhaseApproveRequest());

      expect(handlers.approvePhase.handle).toHaveBeenCalledWith(
        anApprovePhaseCommand(),
      );
    });

    it("should return NO_PHASE_AWAITING_APPROVAL when there is nothing to approve", async () => {
      handlers.approvePhase.handle.mockImplementation(() => {
        throw new Error("NO_PHASE_AWAITING_APPROVAL");
      });

      const response = await handleMessage(aPhaseApproveRequest({ id: 9 }));

      expect(response).toEqual(aNoPhaseAwaitingApprovalErrorResponse());
    });
  });

  describe("phase.reject", () => {
    it("should return the phase, its new state and the feedback", async () => {
      const response = await handleMessage(aPhaseRejectRequest());

      expect(response).toEqual(aPhaseRejectSuccessResponse());
    });

    it("should hand the workflow and the feedback to the handler", async () => {
      await handleMessage(aPhaseRejectRequest());

      expect(handlers.rejectPhase.handle).toHaveBeenCalledWith(
        aRejectPhaseCommand(),
      );
    });
  });

  describe("phase.setResult", () => {
    it("should return the phase and its state", async () => {
      const response = await handleMessage(aPhaseSetResultRequest());

      expect(response).toEqual(aPhaseSetResultSuccessResponse());
    });

    it("should hand the phase, the workflow and the payload to the handler", async () => {
      await handleMessage(aPhaseSetResultRequest());

      expect(handlers.setPhaseResult.handle).toHaveBeenCalledWith(
        aSetPhaseResultCommand(),
      );
    });

    it("should return PHASE_NOT_FOUND when the phase does not exist", async () => {
      handlers.setPhaseResult.handle.mockImplementation(() => {
        throw new Error("PHASE_NOT_FOUND");
      });

      const response = await handleMessage(aPhaseSetResultRequest({ id: 6 }));

      expect(response).toEqual(aPhaseNotFoundErrorResponse());
    });
  });

  describe("workflow.create", () => {
    it("should return the created workflow with its GRILLING phase", async () => {
      const response = await handleMessage(aWorkflowCreateRequest());

      expect(response).toEqual(aWorkflowCreateSuccessResponse());
    });

    it("should hand the prompt to the handler", async () => {
      await handleMessage(aWorkflowCreateRequest());

      expect(handlers.createWorkflow.handle).toHaveBeenCalledWith(
        aCreateWorkflowCommand(),
      );
    });
  });

  describe("workflow.get", () => {
    it("should return the workflow with its phases", async () => {
      const response = await handleMessage(aWorkflowGetRequest());

      expect(response).toEqual(aWorkflowGetSuccessResponse());
    });

    it("should hand the workflow to the handler", async () => {
      await handleMessage(aWorkflowGetRequest());

      expect(handlers.getWorkflow.handle).toHaveBeenCalledWith(aGetWorkflowQuery());
    });
  });

  describe("tool routing", () => {
    it("should return an error result for an unknown tool", () => {
      const callTool = createToolDispatch(aToolHandlers());

      expect(callTool("phase.unknown", aValidPhaseCreateArgs())).toEqual(
        anUnknownToolResult(),
      );
    });
  });
});
