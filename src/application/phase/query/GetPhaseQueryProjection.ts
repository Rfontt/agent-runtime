import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";
import type { WorkflowPhaseView } from "../../workflow/query/WorkflowPhaseView.ts";

export type GetPhaseQueryProjection = {
  workflowId: WorkflowId;
  phase: WorkflowPhaseView;
};
