export const WORKFLOW_FIND_SCHEMA = {
  type: "object",
  properties: {
    workflowId: {
      type: "string",
      minLength: 1,
      description: "Workflow identifier.",
    },
  },
  required: ["workflowId"],
  additionalProperties: false,
};
