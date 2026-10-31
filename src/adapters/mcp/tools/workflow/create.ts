import type { CreateWorkflowHandler } from "../../../../application/workflow/command/CreateWorkflowHandler.ts";
import type { CreateWorkflowCommand } from "../../../../application/workflow/command/CreateWorkflowCommand.ts";
import { WORKFLOW_CREATE_SCHEMA } from "../schemas/workflowCreateSchema.ts";
import type { ToolResult } from "../ToolResult.ts";

export const WORKFLOW_CREATE_TOOL = {
  name: "workflow.create",
  description: "Creates a new workflow with its first GRILLING phase.",
  inputSchema: WORKFLOW_CREATE_SCHEMA,
};

export const createWorkflowCall = (
  handler: Pick<CreateWorkflowHandler, "handle">,
  args: Record<string, unknown>,
): ToolResult => {
  const command: CreateWorkflowCommand = {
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