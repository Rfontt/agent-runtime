import type { GetPhaseHandler } from "../../../../application/phase/query/GetPhaseHandler.ts";
import type { GetPhaseQuery } from "../../../../application/phase/query/GetPhaseQuery.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../domain/phase/PhaseId.ts";
import { PHASE_GET_SCHEMA } from "../schemas/phaseGetSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const PHASE_GET_TOOL = {
  name: "phase.get",
  description: "Reads one phase of a workflow with its state and result.",
  inputSchema: PHASE_GET_SCHEMA,
};

export const getPhaseCall = (
  handler: Pick<GetPhaseHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const query: GetPhaseQuery = {
    workflowId: new WorkflowId(args.workflowId as string),
    phaseId: new PhaseId(args.phaseId as string),
  };

  const result = handler.handle(query);

  return {
    text: JSON.stringify({
      workflowId: result.workflowId.value,
      phaseId: result.phase.phaseId.value,
      phaseType: result.phase.phaseType,
      state: result.phase.state,
      result: result.phase.result,
    }),
    isError: false,
  };
};
