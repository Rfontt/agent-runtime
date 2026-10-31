import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";
import type { PhaseProjection } from "./PhaseProjection.ts";

export type FindPhaseQueryProjection = {
  workflowId: WorkflowId;
  phase: PhaseProjection;
};
