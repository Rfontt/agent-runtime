import type { PhaseId } from "./PhaseId.ts";
import type { WorkflowId } from "../workflow/WorkflowId.ts";

export type SetPhaseResultRequest = {
  phaseId: PhaseId;
  workflowId: WorkflowId;
  result: Record<string, unknown>;
};
