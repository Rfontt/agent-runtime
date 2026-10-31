import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";

export type ApprovePhaseCommand = {
  workflowId: WorkflowId;
};