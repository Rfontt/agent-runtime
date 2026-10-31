import type { SetPhaseResultHandler } from "../../../../application/phase/command/SetPhaseResultHandler.ts";
import type { SetPhaseResultCommand } from "../../../../application/phase/command/SetPhaseResultCommand.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../domain/phase/PhaseId.ts";
import { PHASE_SET_RESULT_SCHEMA } from "../schemas/phaseSetResultSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const PHASE_SET_RESULT_TOOL = {
  name: "phase.setResult",
  description: "Sets the result payload on a phase.",
  inputSchema: PHASE_SET_RESULT_SCHEMA,
};

export const setPhaseResultCall = (
  handler: Pick<SetPhaseResultHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const command: SetPhaseResultCommand = {
    phaseId: new PhaseId(args.phaseId as string),
    workflowId: new WorkflowId(args.workflowId as string),
    result: args.result as Record<string, unknown>,
  };

  const result = handler.handle(command);

  return {
    text: JSON.stringify({
      phaseId: result.phaseId.value,
      workflowId: result.workflowId.value,
      state: result.state,
    }),
    isError: false,
  };
};