import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";
import type { PhaseId } from "../../../domain/phase/PhaseId.ts";

export type FindPhaseQuery = {
  workflowId: WorkflowId;
  phaseId: PhaseId;
};
