import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";
import type { WorkflowState } from "../../../domain/workflow/WorkflowState.ts";
import type { PhaseProjection } from "../../phase/query/PhaseProjection.ts";

export type FindWorkflowQueryProjection = {
  workflowId: WorkflowId;
  prompt: string;
  state: WorkflowState;
  phases: PhaseProjection[];
};
