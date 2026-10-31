import type { JsonRpcRequest } from "../../../src/adapters/mcp/mcp-server.ts";
import type { ToolResult } from "../../../src/adapters/mcp/tools/ToolResult.ts";
import { PHASE_ADVANCE_TOOL } from "../../../src/adapters/mcp/tools/phase/advance.ts";
import { PHASE_APPROVE_TOOL } from "../../../src/adapters/mcp/tools/phase/approve.ts";
import { PHASE_CREATE_TOOL } from "../../../src/adapters/mcp/tools/phase/create.ts";
import { PHASE_FIND_TOOL } from "../../../src/adapters/mcp/tools/phase/find.ts";
import { PHASE_REJECT_TOOL } from "../../../src/adapters/mcp/tools/phase/reject.ts";
import { PHASE_REWORK_TOOL } from "../../../src/adapters/mcp/tools/phase/rework.ts";
import { PHASE_SET_RESULT_TOOL } from "../../../src/adapters/mcp/tools/phase/set-result.ts";
import { WORKFLOW_START_TOOL } from "../../../src/adapters/mcp/tools/workflow/start.ts";
import { WORKFLOW_FIND_TOOL } from "../../../src/adapters/mcp/tools/workflow/find.ts";

const WORKFLOW_UUID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";

export const anInitializeRequest = (): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id: 1,
  method: "initialize",
  params: { protocolVersion: "2025-06-18" },
});

export const anInitializeResponse = (): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id: 1,
  result: {
    protocolVersion: "2025-06-18",
    capabilities: { tools: {} },
    serverInfo: { name: "agent-runtime", version: "2.0.0" },
  },
});

export const aToolsListRequest = (): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id: 2,
  method: "tools/list",
});

export const aToolsListResponse = (): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id: 2,
  result: {
    tools: [
      PHASE_ADVANCE_TOOL,
      PHASE_APPROVE_TOOL,
      PHASE_CREATE_TOOL,
      PHASE_FIND_TOOL,
      PHASE_REJECT_TOOL,
      PHASE_REWORK_TOOL,
      PHASE_SET_RESULT_TOOL,
      WORKFLOW_START_TOOL,
      WORKFLOW_FIND_TOOL,
    ],
  },
});

export const anUnknownMethodRequest = (): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id: 7,
  method: "unknown/method",
});

export const aMethodNotFoundError = (): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id: 7,
  error: { code: -32601, message: "Method not found" },
});

export const aNotification = (): JsonRpcRequest => ({
  jsonrpc: "2.0",
  method: "notifications/initialized",
});

export const aToolCallArgs = (): Record<string, unknown> => ({
  workflowId: WORKFLOW_UUID,
});

export const aToolCallRequest = (): JsonRpcRequest => ({
  jsonrpc: "2.0",
  id: 3,
  method: "tools/call",
  params: { name: "phase.create", arguments: aToolCallArgs() },
});

export const anOkToolResult = (): ToolResult => ({
  text: "ok",
  isError: false,
});

export const aToolCallResponse = (): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id: 3,
  result: {
    content: [{ type: "text", text: "ok" }],
    isError: false,
  },
});
