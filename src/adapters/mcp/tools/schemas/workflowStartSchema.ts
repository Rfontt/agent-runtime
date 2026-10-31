export const WORKFLOW_START_SCHEMA = {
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
};
