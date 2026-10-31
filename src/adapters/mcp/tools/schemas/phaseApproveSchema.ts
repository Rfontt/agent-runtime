export const PHASE_APPROVE_SCHEMA = {
  type: "object",
  properties: {
    workflowId: {
      type: "string",
      minLength: 1,
      description: "Workflow whose last phase is awaiting approval.",
    },
  },
  required: ["workflowId"],
  additionalProperties: false,
};
