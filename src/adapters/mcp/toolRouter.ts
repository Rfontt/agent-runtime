import type { AddPhaseHandler } from "../../application/phase/AddPhaseHandler.ts";
import type { SetPhaseResultHandler } from "../../application/phase/SetPhaseResultHandler.ts";
import type { CreateWorkflowHandler } from "../../application/workflow/CreateWorkflowHandler.ts";
import { PHASE_CREATE_TOOL, createPhaseCall } from "./tools/phase/create.ts";
import { PHASE_SET_RESULT_TOOL, setPhaseResultCall } from "./tools/phase/set-result.ts";
import { WORKFLOW_CREATE_TOOL, createWorkflowCall } from "./tools/workflow/create.ts";

export type Tool = {
  name: string;
  description: string;
  inputSchema: unknown;
};

export type ToolResult = {
  text: string;
  isError: boolean;
};

export type ToolCall = (args: Record<string, unknown>) => ToolResult;

export type ToolRouter = (
  name: string,
  args: Record<string, unknown>,
) => ToolResult;

export type ToolHandlers = {
  addPhase: Pick<AddPhaseHandler, "handle">;
  setPhaseResult: Pick<SetPhaseResultHandler, "handle">;
  createWorkflow: Pick<CreateWorkflowHandler, "handle">;
};

export const MCP_TOOLS: Tool[] = [
  PHASE_CREATE_TOOL,
  PHASE_SET_RESULT_TOOL,
  WORKFLOW_CREATE_TOOL,
];

export const createToolRouter = (handlers: ToolHandlers): ToolRouter => {
  const toolMap: Record<string, ToolCall> = {
    "phase.create": (args) => createPhaseCall(handlers.addPhase, args),
    "phase.setResult": (args) => setPhaseResultCall(handlers.setPhaseResult, args),
    "workflow.create": (args) => createWorkflowCall(handlers.createWorkflow, args),
  };

  const unknownTool = (name: string): ToolCall => (_args) => ({
    text: `ERROR: unknown tool ${name}`,
    isError: true,
  });

  return (name, args) => {
    try {
      return (toolMap[name] || unknownTool(name))(args);
    } catch (error) {
      return { text: `ERROR: ${(error as Error).message}`, isError: true };
    }
  };
};
