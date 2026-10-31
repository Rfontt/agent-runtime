export const PHASE_REWORK_SCHEMA = {
  type: "object",
  properties: {
    workflowId: {
      type: "string",
      minLength: 1,
      description: "Workflow whose last phase is reproved.",
    },
  },
  required: ["workflowId"],
  additionalProperties: false,
};