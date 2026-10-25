import type { SetPhaseResultHandler } from "../../../../application/phase/SetPhaseResultHandler.ts";
import type { SetPhaseResultCommand } from "../../../../application/phase/SetPhaseResultHandler.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../domain/phase/PhaseId.ts";

export const PHASE_SET_RESULT_TOOL = {
  name: "phase.setResult",
  description: "Sets the result payload on a phase.",
  inputSchema: {
    type: "object",
    properties: {
      phaseId: {
        type: "string",
        minLength: 1,
        description: "Phase identifier.",
      },
      workflowId: {
        type: "string",
        minLength: 1,
        description: "Workflow identifier.",
      },
      result: {
        type: "object",
        description: "Result payload to attach to the phase.",
      },
    },
    required: ["phaseId", "workflowId", "result"],
    additionalProperties: false,
  },
};

export const setPhaseResultCall = (
  handler: SetPhaseResultHandler,
  args: Record<string, unknown>,
): { text: string; isError: boolean } => {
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