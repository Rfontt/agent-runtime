import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";

export type AdvancePhaseCommand = {
  workflowId: WorkflowId;
};