import type { WorkflowId } from "../../../domain/workflow/WorkflowId.ts";
import type { PhaseId } from "../../../domain/phase/PhaseId.ts";
import type { PhaseType } from "../../../domain/phase/PhaseType.ts";
import type { PhaseState } from "../../../domain/phase/PhaseState.ts";

export type StartWorkflowCommandResult = {
  workflowId: WorkflowId;
  phaseId: PhaseId;
  phaseType: PhaseType;
  state: PhaseState;
};