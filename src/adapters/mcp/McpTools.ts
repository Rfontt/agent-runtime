import type { Tool } from "./tools/Tool.ts";
import { PHASE_ADVANCE_TOOL } from "./tools/phase/advance.ts";
import { PHASE_APPROVE_TOOL } from "./tools/phase/approve.ts";
import { PHASE_CREATE_TOOL } from "./tools/phase/create.ts";
import { PHASE_FIND_TOOL } from "./tools/phase/find.ts";
import { PHASE_REJECT_TOOL } from "./tools/phase/reject.ts";
import { PHASE_REWORK_TOOL } from "./tools/phase/rework.ts";
import { PHASE_SET_RESULT_TOOL } from "./tools/phase/set-result.ts";
import { WORKFLOW_START_TOOL } from "./tools/workflow/start.ts";
import { WORKFLOW_FIND_TOOL } from "./tools/workflow/find.ts";

export const MCP_TOOLS: Tool[] = [
  PHASE_ADVANCE_TOOL,
  PHASE_APPROVE_TOOL,
  PHASE_CREATE_TOOL,
  PHASE_FIND_TOOL,
  PHASE_REJECT_TOOL,
  PHASE_REWORK_TOOL,
  PHASE_SET_RESULT_TOOL,
  WORKFLOW_START_TOOL,
  WORKFLOW_FIND_TOOL,
];
