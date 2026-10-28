export const WORKFLOW_CREATE_SCHEMA = {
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
