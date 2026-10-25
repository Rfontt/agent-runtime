export const PHASE_SET_RESULT_SCHEMA = {
  type: "object",
  properties: {
    phaseId: {
      type: "string",
      minLength: 1,
      description: "Phase identifier.",
    },
    workflowId: {
      type: "string",
      minLength: 1,
      description: "Workflow identifier.",
    },
    result: {
      type: "object",
      description: "Result payload to attach to the phase.",
    },
  },
  required: ["phaseId", "workflowId", "result"],
  additionalProperties: false,
};
