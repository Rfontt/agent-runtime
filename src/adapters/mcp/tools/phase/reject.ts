import type { RejectPhaseHandler } from "../../../../application/phase/command/RejectPhaseHandler.ts";
import type { RejectPhaseCommand } from "../../../../application/phase/command/RejectPhaseCommand.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import { PHASE_REJECT_SCHEMA } from "../schemas/phaseRejectSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const PHASE_REJECT_TOOL = {
  name: "phase.reject",
  description: "Rejects the last phase of a workflow with feedback, moving it from AWAITING_APPROVAL to REPROVED.",
  inputSchema: PHASE_REJECT_SCHEMA,
};

export const rejectPhaseCall = (
  handler: Pick<RejectPhaseHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const command: RejectPhaseCommand = {
    workflowId: new WorkflowId(args.workflowId as string),
    feedback: args.feedback as string,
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
