export const PHASE_FIND_SCHEMA = {
  type: "object",
  properties: {
    workflowId: {
      type: "string",
      minLength: 1,
      description: "Workflow identifier.",
    },
    phaseId: {
      type: "string",
      minLength: 1,
      description: "Phase identifier.",
    },
  },
  required: ["workflowId", "phaseId"],
  additionalProperties: false,
};
