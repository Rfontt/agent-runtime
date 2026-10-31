export const PHASE_REJECT_SCHEMA = {
  type: "object",
  properties: {
    workflowId: {
      type: "string",
      minLength: 1,
      description: "Workflow whose last phase is awaiting approval.",
    },
    feedback: {
      type: "string",
      minLength: 1,
      description: "Why the phase was rejected.",
    },
  },
  required: ["workflowId", "feedback"],
  additionalProperties: false,
};
