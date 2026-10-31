import type { GetWorkflowHandler } from "../../../../application/workflow/query/GetWorkflowHandler.ts";
import type { GetWorkflowQuery } from "../../../../application/workflow/query/GetWorkflowQuery.ts";
import { WorkflowId } from "../../../../domain/workflow/WorkflowId.ts";
import { WORKFLOW_GET_SCHEMA } from "../schemas/workflowGetSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const WORKFLOW_GET_TOOL = {
  name: "workflow.get",
  description: "Reads a workflow with its phases, states and results.",
  inputSchema: WORKFLOW_GET_SCHEMA,
};

export const getWorkflowCall = (
  handler: Pick<GetWorkflowHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const query: GetWorkflowQuery = {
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
      })),
    }),
    isError: false,
  };
};
