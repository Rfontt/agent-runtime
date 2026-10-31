import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";
import type { PhaseId } from "../../../domain/phase/PhaseId.ts";
import type { PhaseState } from "../../../domain/phase/PhaseState.ts";

export type ApprovePhaseCommandResult = {
  workflowId: WorkflowId;
  phaseId: PhaseId;
  previousState: PhaseState;
  newState: PhaseState;
};