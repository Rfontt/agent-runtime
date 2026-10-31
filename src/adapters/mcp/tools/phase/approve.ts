import type { ApprovePhaseHandler } from "../../../../application/phase/command/ApprovePhaseHandler.ts";
import type { ApprovePhaseCommand } from "../../../../application/phase/command/ApprovePhaseCommand.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import { PHASE_APPROVE_SCHEMA } from "../schemas/phaseApproveSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const PHASE_APPROVE_TOOL = {
  name: "phase.approve",
  description: "Approves the last phase of a workflow, moving it from AWAITING_APPROVAL to APPROVED.",
  inputSchema: PHASE_APPROVE_SCHEMA,
};

export const approvePhaseCall = (
  handler: Pick<ApprovePhaseHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const command: ApprovePhaseCommand = {
    workflowId: new WorkflowId(args.workflowId as string),
  };

  const result = handler.handle(command);

  return {
    text: JSON.stringify({
      workflowId: result.workflowId.value,
      phaseId: result.phaseId.value,
      previousState: result.previousState,
      newState: result.newState,
    }),
    isError: false,
  };
};
