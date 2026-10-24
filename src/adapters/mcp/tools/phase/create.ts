import type { AddPhaseHandler } from "../../../../application/phase/AddPhaseHandler.ts";
import type { AddPhaseCommand } from "../../../../application/phase/AddPhaseCommand.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import type { PhaseType } from "../../../../domain/phase/PhaseType.ts";

export const PHASE_CREATE_TOOL = {
  name: "phase.create",
  description: "Adds a phase to an existing workflow.",
  inputSchema: {
    type: "object",
    properties: {
      workflowId: {
        type: "string",
        minLength: 1,
        description: "Existing workflow identifier.",
      },
      phaseType: {
        type: "string",
        enum: ["GRILLING", "PLANNING", "REVIEWING", "IMPLEMENTING"],
        description: "Type of phase to create.",
      },
    },
    required: ["workflowId", "phaseType"],
    additionalProperties: false,
  },
};

export const createPhaseCall = (
  handler: AddPhaseHandler,
  args: Record<string, unknown>,
): { text: string; isError: boolean } => {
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