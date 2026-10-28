export const PHASE_CREATE_SCHEMA = {
  type: "object",
  properties: {
    workflowId: {
      type: "string",
      minLength: 1,
      description: "Existing workflow identifier.",
    },
    phaseType: {
      type: "string",
      enum: ["GRILLING", "PLANNING", "REVIEWING", "IMPLEMENTING"],
      description: "Type of phase to create.",
    },
  },
  required: ["workflowId", "phaseType"],
  additionalProperties: false,
};
