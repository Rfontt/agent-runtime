import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";

export type RejectPhaseCommand = {
  workflowId: WorkflowId;
  feedback: string;
};
