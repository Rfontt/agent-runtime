import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";
import type { PhaseType } from "../../../domain/phase/PhaseType.ts";

export type AddPhaseCommand = {
  workflowId: WorkflowId;
  phaseType: PhaseType;
};