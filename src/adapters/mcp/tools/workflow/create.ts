import type { CreateWorkflowHandler } from "../../../../application/workflow/CreateWorkflowHandler.ts";
import type { CreateWorkflowCommand } from "../../../../application/workflow/CreateWorkflowCommand.ts";

export const WORKFLOW_CREATE_TOOL = {
  name: "workflow.create",
  description: "Creates a new workflow with its first GRILLING phase.",
  inputSchema: {
    type: "object",
    properties: {
      prompt: {
        type: "string",
        minLength: 1,
        description: "Original user request.",
      },
    },
    required: ["prompt"],
    additionalProperties: false,
  },
};

export const createWorkflowCall = (
  handler: CreateWorkflowHandler,
  args: Record<string, unknown>,
): { text: string; isError: boolean } => {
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