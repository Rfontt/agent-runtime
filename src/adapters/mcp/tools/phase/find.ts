import type { FindPhaseQueryHandler } from "../../../../application/phase/query/FindPhaseQueryHandler.ts";
import type { FindPhaseQuery } from "../../../../application/phase/query/FindPhaseQuery.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../domain/phase/PhaseId.ts";
import { PHASE_FIND_SCHEMA } from "../schemas/phaseFindSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const PHASE_FIND_TOOL = {
  name: "phase.find",
  description: "Reads one phase of a workflow with its state and result.",
  inputSchema: PHASE_FIND_SCHEMA,
};

export const findPhaseCall = (
  handler: Pick<FindPhaseQueryHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const query: FindPhaseQuery = {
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
      feedback: result.phase.feedback,
    }),
    isError: false,
  };
};
