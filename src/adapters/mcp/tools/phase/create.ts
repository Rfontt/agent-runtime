import type { AddPhaseHandler } from "../../../../application/phase/command/AddPhaseHandler.ts";
import type { AddPhaseCommand } from "../../../../application/phase/command/AddPhaseCommand.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import type { PhaseType } from "../../../../domain/phase/PhaseType.ts";
import { PHASE_CREATE_SCHEMA } from "../schemas/phaseCreateSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const PHASE_CREATE_TOOL = {
  name: "phase.create",
  description: "Adds a phase to an existing workflow.",
  inputSchema: PHASE_CREATE_SCHEMA,
};

export const createPhaseCall = (
  handler: Pick<AddPhaseHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const command: AddPhaseCommand = {
    workflowId: new WorkflowId(args.workflowId as string),
    phaseType: args.phaseType as PhaseType,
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