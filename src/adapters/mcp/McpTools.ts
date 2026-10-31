import type { Tool } from "./tools/Tool.ts";
import { PHASE_APPROVE_TOOL } from "./tools/phase/approve.ts";
import { PHASE_CREATE_TOOL } from "./tools/phase/create.ts";
import { PHASE_GET_TOOL } from "./tools/phase/get.ts";
import { PHASE_REJECT_TOOL } from "./tools/phase/reject.ts";
import { PHASE_SET_RESULT_TOOL } from "./tools/phase/set-result.ts";
import { WORKFLOW_CREATE_TOOL } from "./tools/workflow/create.ts";
import { WORKFLOW_GET_TOOL } from "./tools/workflow/get.ts";

export const MCP_TOOLS: Tool[] = [
  PHASE_APPROVE_TOOL,
  PHASE_CREATE_TOOL,
  PHASE_GET_TOOL,
  PHASE_REJECT_TOOL,
  PHASE_SET_RESULT_TOOL,
  WORKFLOW_CREATE_TOOL,
  WORKFLOW_GET_TOOL,
];
