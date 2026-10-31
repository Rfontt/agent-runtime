import type { StartWorkflowHandler } from "../../../../application/workflow/command/StartWorkflowHandler.ts";
import type { StartWorkflowCommand } from "../../../../application/workflow/command/StartWorkflowCommand.ts";
import { WORKFLOW_START_SCHEMA } from "../schemas/workflowStartSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const WORKFLOW_START_TOOL = {
  name: "workflow.start",
  description: "Creates a new workflow with its first GRILLING phase.",
  inputSchema: WORKFLOW_START_SCHEMA,
};

export const startWorkflowCall = (
  handler: Pick<StartWorkflowHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const command: StartWorkflowCommand = {
    prompt: args.prompt as string,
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