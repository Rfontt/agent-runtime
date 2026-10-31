import type { ToolCall } from "./ToolCall.ts";
import type { ToolHandlers } from "./ToolHandlers.ts";
import type { ToolResult } from "./ToolResult.ts";
import { approvePhaseCall } from "./phase/approve.ts";
import { createPhaseCall } from "./phase/create.ts";
import { findPhaseCall } from "./phase/find.ts";
import { rejectPhaseCall } from "./phase/reject.ts";
import { setPhaseResultCall } from "./phase/set-result.ts";
import { createWorkflowCall } from "./workflow/create.ts";
import { findWorkflowCall } from "./workflow/find.ts";

export type ToolDispatch = (
  name: string,
  args: Record<string, unknown>,
) => ToolResult;

export const createToolDispatch = (handlers: ToolHandlers): ToolDispatch => {
  const toolMap: Record<string, ToolCall> = {
    "phase.approve": (args) => approvePhaseCall(handlers.approvePhase, args),
    "phase.create": (args) => createPhaseCall(handlers.addPhase, args),
    "phase.find": (args) => findPhaseCall(handlers.findPhase, args),
    "phase.reject": (args) => rejectPhaseCall(handlers.rejectPhase, args),
    "phase.setResult": (args) => setPhaseResultCall(handlers.setPhaseResult, args),
    "workflow.create": (args) => createWorkflowCall(handlers.createWorkflow, args),
    "workflow.find": (args) => findWorkflowCall(handlers.findWorkflow, args),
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
