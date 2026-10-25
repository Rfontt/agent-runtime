import type { PhaseId } from "./PhaseId.ts";
import type { WorkflowId } from "../workflow/WorkflowId.ts";
import type { PhaseState } from "./PhaseState.ts";

export type PhaseResult = {
  phaseId: PhaseId;
  workflowId: WorkflowId;
  state: PhaseState;
};
