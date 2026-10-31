import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";

export type ReworkPhaseCommand = {
  workflowId: WorkflowId;
};