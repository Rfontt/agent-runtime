import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";
import type { PhaseId } from "../../../domain/phase/PhaseId.ts";

export type SetPhaseResultCommand = {
  phaseId: PhaseId;
  workflowId: WorkflowId;
  result: Record<string, unknown>;
};
