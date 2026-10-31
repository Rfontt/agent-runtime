export const PHASE_ADVANCE_SCHEMA = {
  type: "object",
  properties: {
    workflowId: {
      type: "string",
      minLength: 1,
      description: "Workflow whose last phase should be advanced to the next type.",
    },
  },
  required: ["workflowId"],
  additionalProperties: false,
};