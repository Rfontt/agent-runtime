import type { FindWorkflowQueryHandler } from "../../../../application/workflow/query/FindWorkflowQueryHandler.ts";
import type { FindWorkflowQuery } from "../../../../application/workflow/query/FindWorkflowQuery.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import { WORKFLOW_FIND_SCHEMA } from "../schemas/workflowFindSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const WORKFLOW_FIND_TOOL = {
  name: "workflow.find",
  description: "Reads a workflow with its phases, states and results.",
  inputSchema: WORKFLOW_FIND_SCHEMA,
};

export const findWorkflowCall = (
  handler: Pick<FindWorkflowQueryHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const query: FindWorkflowQuery = {
    workflowId: new WorkflowId(args.workflowId as string),
  };

  const result = handler.handle(query);

  return {
    text: JSON.stringify({
      workflowId: result.workflowId.value,
      prompt: result.prompt,
      state: result.state,
      phases: result.phases.map((phase) => ({
        phaseId: phase.phaseId.value,
        phaseType: phase.phaseType,
        state: phase.state,
        result: phase.result,
        feedback: phase.feedback,
      })),
    }),
    isError: false,
  };
};
