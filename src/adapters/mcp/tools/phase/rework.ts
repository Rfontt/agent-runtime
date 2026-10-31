import type { ReworkPhaseHandler } from "../../../../application/phase/command/ReworkPhaseHandler.ts";
import type { ReworkPhaseCommand } from "../../../../application/phase/command/ReworkPhaseCommand.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import { PHASE_REWORK_SCHEMA } from "../schemas/phaseReworkSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const PHASE_REWORK_TOOL = {
  name: "phase.rework",
  description: "Reworks a reproved phase back to IN_PROGRESS keeping its result and feedback.",
  inputSchema: PHASE_REWORK_SCHEMA,
};

export const reworkPhaseCall = (
  handler: Pick<ReworkPhaseHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const command: ReworkPhaseCommand = {
    workflowId: new WorkflowId(args.workflowId as string),
  };

  const result = handler.handle(command);

  return {
    text: JSON.stringify({
      workflowId: result.workflowId.value,
      phaseId: result.phaseId.value,
      previousState: result.previousState,
      newState: result.newState,
      feedback: result.feedback,
    }),
    isError: false,
  };
};