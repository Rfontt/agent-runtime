import type { AdvancePhaseHandler } from "../../../../application/phase/command/AdvancePhaseHandler.ts";
import type { AdvancePhaseCommand } from "../../../../application/phase/command/AdvancePhaseCommand.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import { PHASE_ADVANCE_SCHEMA } from "../schemas/phaseAdvanceSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const PHASE_ADVANCE_TOOL = {
  name: "phase.advance",
  description:
    "Advances the last phase of a workflow to the next type, derived from the phase flow.",
  inputSchema: PHASE_ADVANCE_SCHEMA,
};

export const advancePhaseCall = (
  handler: Pick<AdvancePhaseHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const command: AdvancePhaseCommand = {
    workflowId: new WorkflowId(args.workflowId as string),
  };

  const result = handler.handle(command);

  return {
    text: JSON.stringify({
      workflowId: result.workflowId.value,
      phaseId: result.phaseId.value,
      phaseType: result.phaseType,
      state: result.state,
    }),
    isError: false,
  };
};