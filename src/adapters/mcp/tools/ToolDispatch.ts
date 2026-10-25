import type { ToolCall } from "./ToolCall.ts";
import type { ToolHandlers } from "./ToolHandlers.ts";
import type { ToolResult } from "./ToolResult.ts";
import { createPhaseCall } from "./phase/create.ts";
import { setPhaseResultCall } from "./phase/set-result.ts";
import { createWorkflowCall } from "./workflow/create.ts";

export type ToolDispatch = (
  name: string,
  args: Record<string, unknown>,
) => ToolResult;

export const createToolDispatch = (handlers: ToolHandlers): ToolDispatch => {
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
