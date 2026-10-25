import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import type { JsonRpcRequest } from "../../../src/adapters/mcp/mcp-server.ts";

export {
  aTempBasePath,
  cleanupTempPath,
  makeHandleMessage,
} from "./mcp-serverTestFixture.ts";

const EXISTING_WORKFLOW_ID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";
const COMPLETED_PHASE_ID = "b2c3d4e5-f6a7-4901-bcde-f12345678901";
const IN_PROGRESS_PHASE_ID = "c3d4e5f6-a7b8-4012-cdef-345678901234";
const UNKNOWN_WORKFLOW_ID = "f9e8d7c6-b5a4-3210-fedc-ba9876543210";
const UNKNOWN_PHASE_ID = "e5f6a7b8-c9d0-4321-fabc-567890123456";

export const EXISTING_WORKFLOW_UUID = EXISTING_WORKFLOW_ID;

export const aWorkflowWithCompletedPhase = (): Workflow =>
  new Workflow(
    new WorkflowId(EXISTING_WORKFLOW_ID),
    "test prompt",
    [new Phase(new PhaseId(COMPLETED_PHASE_ID), "GRILLING", "COMPLETED")],
    "IN_PROGRESS",
  );

export const aWorkflowWithInProgressPhase = (): Workflow =>
  new Workflow(
    new WorkflowId(EXISTING_WORKFLOW_ID),
    "test prompt",
    [new Phase(new PhaseId(IN_PROGRESS_PHASE_ID), "GRILLING", "IN_PROGRESS")],
    "IN_PROGRESS",
  );

export const aValidPhaseCreateArgs = (): Record<string, unknown> => ({
  workflowId: EXISTING_WORKFLOW_ID,
  phaseType: "PLANNING",
});

export const anUnknownWorkflowArgs = (): Record<string, unknown> => ({
  workflowId: UNKNOWN_WORKFLOW_ID,
  phaseType: "PLANNING",
});

export const aValidWorkflowCreateArgs = (): Record<string, unknown> => ({
  prompt: "Create a Marketplace aggregate",
});

export const PHASE_UUID = "d4e5f6a7-b8c9-4012-defa-234567890123";
export const WORKFLOW_UUID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";

export const aPhaseCreateSuccessResponse = ({
  id = 1,
  workflowId = EXISTING_WORKFLOW_UUID,
  phaseId = PHASE_UUID,
}: {
  id?: number;
  workflowId?: string;
  phaseId?: string;
} = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [
      {
        type: "text",
        text: JSON.stringify({
          workflowId,
          phaseId,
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
    content: [{ type: "text", text: "ERROR: Cannot add phase: last phase is not concluded" }],
    isError: true,
  },
});

export const aWorkflowCreateSuccessResponse = ({
  id = 4,
  workflowId = WORKFLOW_UUID,
  phaseId = PHASE_UUID,
}: {
  id?: number;
  workflowId?: string;
  phaseId?: string;
} = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    content: [
      {
        type: "text",
        text: JSON.stringify({
          workflowId,
          phaseId,
          phaseType: "GRILLING",
          state: "IN_PROGRESS",
        }),
      },
    ],
    isError: false,
  },
});

export const aPhaseCreateRequest = ({
  id = 1,
  args = aValidPhaseCreateArgs(),
}: {
  id?: number;
  args?: Record<string, unknown>;
} = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "phase.create", arguments: args },
});

export const aWorkflowCreateRequest = ({
  id = 4,
  args = aValidWorkflowCreateArgs(),
}: {
  id?: number;
  args?: Record<string, unknown>;
} = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "workflow.create", arguments: args },
});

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

export const aValidPhaseSetResultArgs = (): Record<string, unknown> => ({
  phaseId: IN_PROGRESS_PHASE_ID,
  workflowId: EXISTING_WORKFLOW_ID,
  result: aGrillMeResult(),
});

export const anUnknownPhaseSetResultArgs = (): Record<string, unknown> => ({
  phaseId: UNKNOWN_PHASE_ID,
  workflowId: EXISTING_WORKFLOW_ID,
  result: aGrillMeResult(),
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
          phaseId: IN_PROGRESS_PHASE_ID,
          workflowId: EXISTING_WORKFLOW_ID,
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

export const aPhaseSetResultRequest = ({
  id = 5,
  args = aValidPhaseSetResultArgs(),
}: {
  id?: number;
  args?: Record<string, unknown>;
} = {}): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id,
  method: "tools/call",
  params: { name: "phase.setResult", arguments: args },
});
