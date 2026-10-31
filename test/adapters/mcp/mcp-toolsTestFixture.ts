import { vi } from "vitest";
import type { Mock } from "vitest";
import type { JsonRpcRequest } from "../../../src/adapters/mcp/mcp-server.ts";
import type { ToolResult } from "../../../src/adapters/mcp/tools/ToolResult.ts";
import type { AddPhaseCommand } from "../../../src/application/phase/AddPhaseCommand.ts";
import type { AddPhaseResult } from "../../../src/application/phase/AddPhaseResult.ts";
import type { GetPhaseQuery } from "../../../src/application/phase/GetPhaseQuery.ts";
import type { GetPhaseResult } from "../../../src/application/phase/GetPhaseResult.ts";
import type { SetPhaseResultCommand } from "../../../src/application/phase/SetPhaseResultCommand.ts";
import type { SetPhaseResultResult } from "../../../src/application/phase/SetPhaseResultResult.ts";
import type { CreateWorkflowCommand } from "../../../src/application/workflow/CreateWorkflowCommand.ts";
import type { CreateWorkflowResult } from "../../../src/application/workflow/CreateWorkflowResult.ts";
import type { GetWorkflowQuery } from "../../../src/application/workflow/GetWorkflowQuery.ts";
import type { GetWorkflowResult } from "../../../src/application/workflow/GetWorkflowResult.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";

const WORKFLOW_UUID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";
const PHASE_UUID = "d4e5f6a7-b8c9-4012-defa-234567890123";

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
  state: "IN_PROGRESS",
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

export type MockedToolHandlers = {
  addPhase: { handle: Mock };
  getPhase: { handle: Mock };
  setPhaseResult: { handle: Mock };
  createWorkflow: { handle: Mock };
  getWorkflow: { handle: Mock };
};

export const aToolHandlers = (): MockedToolHandlers => ({
  addPhase: { handle: vi.fn().mockReturnValue(anAddPhaseResult()) },
  getPhase: { handle: vi.fn().mockReturnValue(aGetPhaseResult()) },
  setPhaseResult: { handle: vi.fn().mockReturnValue(aSetPhaseResultResult()) },
  createWorkflow: { handle: vi.fn().mockReturnValue(aCreateWorkflowResult()) },
  getWorkflow: { handle: vi.fn().mockReturnValue(aGetWorkflowResult()) },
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
          state: "IN_PROGRESS",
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

export const READS_PHASE_TYPE = "GRILLING";

export const aValidWorkflowGetArgs = (): Record<string, unknown> => ({
  workflowId: WORKFLOW_UUID,
});

export const aValidPhaseGetArgs = (): Record<string, unknown> => ({
  workflowId: WORKFLOW_UUID,
  phaseId: PHASE_UUID,
});

export const aGetWorkflowQuery = (): GetWorkflowQuery => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
});

export const aGetWorkflowResult = (): GetWorkflowResult => ({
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

export const aGetPhaseQuery = (): GetPhaseQuery => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phaseId: new PhaseId(PHASE_UUID),
});

export const aGetPhaseResult = (): GetPhaseResult => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phase: {
    phaseId: new PhaseId(PHASE_UUID),
    phaseType: READS_PHASE_TYPE,
    state: "IN_PROGRESS",
    result: undefined,
  },
});

export const aWorkflowGetRequest = ({
  id = 10,
}: { id?: number } = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "workflow.get", arguments: aValidWorkflowGetArgs() },
});

export const aWorkflowGetSuccessResponse = ({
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

export const aPhaseGetRequest = ({
  id = 11,
}: { id?: number } = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "phase.get", arguments: aValidPhaseGetArgs() },
});

export const aPhaseGetSuccessResponse = ({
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
