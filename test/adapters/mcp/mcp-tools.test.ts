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
  aPhaseReworkRequest,
  aPhaseReworkSuccessResponse,
  aNoPhaseAwaitingApprovalErrorResponse,
  anApprovePhaseCommand,
  aRejectPhaseCommand,
  aReworkPhaseCommand,
  aWorkflowStartRequest,
  aWorkflowStartSuccessResponse,
  aStartWorkflowCommand,
  aWorkflowFindRequest,
  aWorkflowFindSuccessResponse,
  aPhaseFindRequest,
  aPhaseFindSuccessResponse,
  aPhaseAdvanceRequest,
  aPhaseAdvanceSuccessResponse,
  anAdvancePhaseCommand,
  aFindWorkflowQuery,
  aFindPhaseQuery,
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

  describe("phase.find", () => {
    it("should return the phase with its state", async () => {
      const response = await handleMessage(aPhaseFindRequest());

      expect(response).toEqual(aPhaseFindSuccessResponse());
    });

    it("should hand the workflow and the phase to the handler", async () => {
      await handleMessage(aPhaseFindRequest());

      expect(handlers.findPhase.handle).toHaveBeenCalledWith(aFindPhaseQuery());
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

  describe("phase.rework", () => {
    it("should return the phase, its new state and the stored feedback", async () => {
      const response = await handleMessage(aPhaseReworkRequest());

      expect(response).toEqual(aPhaseReworkSuccessResponse());
    });

    it("should hand the workflow to the handler", async () => {
      await handleMessage(aPhaseReworkRequest());

      expect(handlers.reworkPhase.handle).toHaveBeenCalledWith(
        aReworkPhaseCommand(),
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

  describe("workflow.start", () => {
    it("should return the created workflow with its GRILLING phase", async () => {
      const response = await handleMessage(aWorkflowStartRequest());

      expect(response).toEqual(aWorkflowStartSuccessResponse());
    });

    it("should hand the prompt to the handler", async () => {
      await handleMessage(aWorkflowStartRequest());

      expect(handlers.startWorkflow.handle).toHaveBeenCalledWith(
        aStartWorkflowCommand(),
      );
    });
  });

  describe("workflow.find", () => {
    it("should return the workflow with its phases", async () => {
      const response = await handleMessage(aWorkflowFindRequest());

      expect(response).toEqual(aWorkflowFindSuccessResponse());
    });

    it("should hand the workflow to the handler", async () => {
      await handleMessage(aWorkflowFindRequest());

      expect(handlers.findWorkflow.handle).toHaveBeenCalledWith(aFindWorkflowQuery());
    });
  });

  describe("phase.advance", () => {
    it("should return the next phase derived from the flow", async () => {
      const response = await handleMessage(aPhaseAdvanceRequest());

      expect(response).toEqual(aPhaseAdvanceSuccessResponse());
    });

    it("should hand the workflow to the handler", async () => {
      await handleMessage(aPhaseAdvanceRequest());

      expect(handlers.advancePhase.handle).toHaveBeenCalledWith(
        anAdvancePhaseCommand(),
      );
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
