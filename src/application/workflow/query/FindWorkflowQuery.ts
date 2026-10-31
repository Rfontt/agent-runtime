import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";

export type FindWorkflowQuery = {
  workflowId: WorkflowId;
};
