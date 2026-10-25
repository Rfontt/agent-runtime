import type { Tool } from "./tools/Tool.ts";
import { PHASE_CREATE_TOOL } from "./tools/phase/create.ts";
import { PHASE_SET_RESULT_TOOL } from "./tools/phase/set-result.ts";
import { WORKFLOW_CREATE_TOOL } from "./tools/workflow/create.ts";

export const MCP_TOOLS: Tool[] = [
  PHASE_CREATE_TOOL,
  PHASE_SET_RESULT_TOOL,
  WORKFLOW_CREATE_TOOL,
];
