import { vi } from "vitest";
import type { Mock } from "vitest";
import type { JsonRpcRequest } from "../../../src/adapters/mcp/mcp-server.ts";
import type { ToolResult } from "../../../src/adapters/mcp/tools/ToolResult.ts";
import type { AddPhaseCommand } from "../../../src/application/phase/command/AddPhaseCommand.ts";
import type { AddPhaseResult } from "../../../src/application/phase/command/AddPhaseResult.ts";
import type { ApprovePhaseCommand } from "../../../src/application/phase/command/ApprovePhaseCommand.ts";
import type { ApprovePhaseResult } from "../../../src/application/phase/command/ApprovePhaseResult.ts";
import type { FindPhaseQuery } from "../../../src/application/phase/query/FindPhaseQuery.ts";
import type { FindPhaseQueryProjection } from "../../../src/application/phase/query/FindPhaseQueryProjection.ts";
import type { RejectPhaseCommand } from "../../../src/application/phase/command/RejectPhaseCommand.ts";
import type { RejectPhaseResult } from "../../../src/application/phase/command/RejectPhaseResult.ts";
import type { SetPhaseResultCommand } from "../../../src/application/phase/command/SetPhaseResultCommand.ts";
import type { SetPhaseResultResult } from "../../../src/application/phase/command/SetPhaseResultResult.ts";
import type { CreateWorkflowCommand } from "../../../src/application/workflow/command/CreateWorkflowCommand.ts";
import type { CreateWorkflowResult } from "../../../src/application/workflow/command/CreateWorkflowResult.ts";
import type { FindWorkflowQuery } from "../../../src/application/workflow/query/FindWorkflowQuery.ts";
import type { FindWorkflowQueryProjection } from "../../../src/application/workflow/query/FindWorkflowQueryProjection.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";

const WORKFLOW_UUID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";
const PHASE_UUID = "d4e5f6a7-b8c9-4012-defa-234567890123";

export const READS_PHASE_TYPE = "GRILLING";
export const REJECTION_FEEDBACK = "endpoint_errors is missing the 404 entry";

export const aGrillMeResult = (): Record<string, unknown> => ({
  schemaVersion: 1,
  answers: [
    {
      questionId: "is_new",
      question: "Is this a new workflow?",
      answer: "new",
    },
  ],
});

export const aValidPhaseCreateArgs = (): Record<string, unknown> => ({
  workflowId: WORKFLOW_UUID,
  phaseType: "PLANNING",
});

export const aValidPhaseSetResultArgs = (): Record<string, unknown> => ({
  phaseId: PHASE_UUID,
  workflowId: WORKFLOW_UUID,
  result: aGrillMeResult(),
});

export const aValidWorkflowCreateArgs = (): Record<string, unknown> => ({
  prompt: "Create a Marketplace aggregate",
});

export const aValidPhaseApproveArgs = (): Record<string, unknown> => ({
  workflowId: WORKFLOW_UUID,
});

export const aValidPhaseRejectArgs = (): Record<string, unknown> => ({
  workflowId: WORKFLOW_UUID,
  feedback: REJECTION_FEEDBACK,
});

export const aValidWorkflowFindArgs = (): Record<string, unknown> => ({
  workflowId: WORKFLOW_UUID,
});

export const aValidPhaseFindArgs = (): Record<string, unknown> => ({
  workflowId: WORKFLOW_UUID,
  phaseId: PHASE_UUID,
});

export const anAddPhaseCommand = (): AddPhaseCommand => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phaseType: "PLANNING",
});

export const anAddPhaseResult = (): AddPhaseResult => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phaseId: new PhaseId(PHASE_UUID),
  phaseType: "PLANNING",
  state: "IN_PROGRESS",
});

export const aSetPhaseResultCommand = (): SetPhaseResultCommand => ({
  phaseId: new PhaseId(PHASE_UUID),
  workflowId: new WorkflowId(WORKFLOW_UUID),
  result: aGrillMeResult(),
});

export const aSetPhaseResultResult = (): SetPhaseResultResult => ({
  phaseId: new PhaseId(PHASE_UUID),
  workflowId: new WorkflowId(WORKFLOW_UUID),
  state: "AWAITING_APPROVAL",
});

export const aCreateWorkflowCommand = (): CreateWorkflowCommand => ({
  prompt: "Create a Marketplace aggregate",
});

export const aCreateWorkflowResult = (): CreateWorkflowResult => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phaseId: new PhaseId(PHASE_UUID),
  phaseType: "GRILLING",
  state: "IN_PROGRESS",
});

export const anApprovePhaseCommand = (): ApprovePhaseCommand => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
});

export const anApprovePhaseResult = (): ApprovePhaseResult => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phaseId: new PhaseId(PHASE_UUID),
  previousState: "AWAITING_APPROVAL",
  newState: "APPROVED",
});

export const aRejectPhaseCommand = (): RejectPhaseCommand => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  feedback: REJECTION_FEEDBACK,
});

export const aRejectPhaseResult = (): RejectPhaseResult => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phaseId: new PhaseId(PHASE_UUID),
  previousState: "AWAITING_APPROVAL",
  newState: "REPROVED",
  feedback: REJECTION_FEEDBACK,
});

export const aFindWorkflowQuery = (): FindWorkflowQuery => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
});

export const aFindWorkflowProjection = (): FindWorkflowQueryProjection => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  prompt: "Create a Marketplace aggregate",
  state: "IN_PROGRESS",
  phases: [
    {
      phaseId: new PhaseId(PHASE_UUID),
      phaseType: READS_PHASE_TYPE,
      state: "IN_PROGRESS",
      result: undefined,
    },
  ],
});

export const aFindPhaseQuery = (): FindPhaseQuery => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phaseId: new PhaseId(PHASE_UUID),
});

export const aFindPhaseProjection = (): FindPhaseQueryProjection => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phase: {
    phaseId: new PhaseId(PHASE_UUID),
    phaseType: READS_PHASE_TYPE,
    state: "IN_PROGRESS",
    result: undefined,
  },
});

export type MockedToolHandlers = {
  addPhase: { handle: Mock };
  approvePhase: { handle: Mock };
  findPhase: { handle: Mock };
  rejectPhase: { handle: Mock };
  setPhaseResult: { handle: Mock };
  createWorkflow: { handle: Mock };
  findWorkflow: { handle: Mock };
};

export const aToolHandlers = (): MockedToolHandlers => ({
  addPhase: { handle: vi.fn().mockReturnValue(anAddPhaseResult()) },
  approvePhase: { handle: vi.fn().mockReturnValue(anApprovePhaseResult()) },
  findPhase: { handle: vi.fn().mockReturnValue(aFindPhaseProjection()) },
  rejectPhase: { handle: vi.fn().mockReturnValue(aRejectPhaseResult()) },
  setPhaseResult: { handle: vi.fn().mockReturnValue(aSetPhaseResultResult()) },
  createWorkflow: { handle: vi.fn().mockReturnValue(aCreateWorkflowResult()) },
  findWorkflow: { handle: vi.fn().mockReturnValue(aFindWorkflowProjection()) },
});

export const aPhaseCreateRequest = ({
  id = 1,
}: { id?: number } = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "phase.create", arguments: aValidPhaseCreateArgs() },
});

export const aPhaseCreateSuccessResponse = ({
  id = 1,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [
      {
        type: "text",
        text: JSON.stringify({
          workflowId: WORKFLOW_UUID,
          phaseId: PHASE_UUID,
          phaseType: "PLANNING",
          state: "IN_PROGRESS",
        }),
      },
    ],
    isError: false,
  },
});

export const aWorkflowNotFoundErrorResponse = ({
  id = 2,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [{ type: "text", text: "ERROR: WORKFLOW_NOT_FOUND" }],
    isError: true,
  },
});

export const aPhaseNotConcludedErrorResponse = ({
  id = 3,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [
      {
        type: "text",
        text: "ERROR: Cannot add phase: last phase is not concluded",
      },
    ],
    isError: true,
  },
});

export const aPhaseSetResultRequest = ({
  id = 5,
}: { id?: number } = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "phase.setResult", arguments: aValidPhaseSetResultArgs() },
});

export const aPhaseSetResultSuccessResponse = ({
  id = 5,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [
      {
        type: "text",
        text: JSON.stringify({
          phaseId: PHASE_UUID,
          workflowId: WORKFLOW_UUID,
          state: "AWAITING_APPROVAL",
        }),
      },
    ],
    isError: false,
  },
});

export const aPhaseNotFoundErrorResponse = ({
  id = 6,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [{ type: "text", text: "ERROR: PHASE_NOT_FOUND" }],
    isError: true,
  },
});

export const aWorkflowCreateRequest = ({
  id = 4,
}: { id?: number } = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "workflow.create", arguments: aValidWorkflowCreateArgs() },
});

export const aWorkflowCreateSuccessResponse = ({
  id = 4,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [
      {
        type: "text",
        text: JSON.stringify({
          workflowId: WORKFLOW_UUID,
          phaseId: PHASE_UUID,
          phaseType: "GRILLING",
          state: "IN_PROGRESS",
        }),
      },
    ],
    isError: false,
  },
});

export const aPhaseApproveRequest = ({
  id = 7,
}: { id?: number } = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "phase.approve", arguments: aValidPhaseApproveArgs() },
});

export const aPhaseApproveSuccessResponse = ({
  id = 7,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [
      {
        type: "text",
        text: JSON.stringify({
          workflowId: WORKFLOW_UUID,
          phaseId: PHASE_UUID,
          previousState: "AWAITING_APPROVAL",
          newState: "APPROVED",
        }),
      },
    ],
    isError: false,
  },
});

export const aPhaseRejectRequest = ({
  id = 8,
}: { id?: number } = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "phase.reject", arguments: aValidPhaseRejectArgs() },
});

export const aPhaseRejectSuccessResponse = ({
  id = 8,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [
      {
        type: "text",
        text: JSON.stringify({
          workflowId: WORKFLOW_UUID,
          phaseId: PHASE_UUID,
          previousState: "AWAITING_APPROVAL",
          newState: "REPROVED",
          feedback: REJECTION_FEEDBACK,
        }),
      },
    ],
    isError: false,
  },
});

export const aNoPhaseAwaitingApprovalErrorResponse = ({
  id = 9,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [{ type: "text", text: "ERROR: NO_PHASE_AWAITING_APPROVAL" }],
    isError: true,
  },
});

export const aWorkflowFindRequest = ({
  id = 10,
}: { id?: number } = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "workflow.find", arguments: aValidWorkflowFindArgs() },
});

export const aWorkflowFindSuccessResponse = ({
  id = 10,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [
      {
        type: "text",
        text: JSON.stringify({
          workflowId: WORKFLOW_UUID,
          prompt: "Create a Marketplace aggregate",
          state: "IN_PROGRESS",
          phases: [
            {
              phaseId: PHASE_UUID,
              phaseType: READS_PHASE_TYPE,
              state: "IN_PROGRESS",
            },
          ],
        }),
      },
    ],
    isError: false,
  },
});

export const aPhaseFindRequest = ({
  id = 11,
}: { id?: number } = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "phase.find", arguments: aValidPhaseFindArgs() },
});

export const aPhaseFindSuccessResponse = ({
  id = 11,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [
      {
        type: "text",
        text: JSON.stringify({
          workflowId: WORKFLOW_UUID,
          phaseId: PHASE_UUID,
          phaseType: READS_PHASE_TYPE,
          state: "IN_PROGRESS",
        }),
      },
    ],
    isError: false,
  },
});

export const anUnknownToolResult = (): ToolResult => ({
  text: "ERROR: unknown tool phase.unknown",
  isError: true,
});
