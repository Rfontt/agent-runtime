export const WORKFLOW_GET_SCHEMA = {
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
