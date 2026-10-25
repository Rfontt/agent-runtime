import type { PhaseId } from "./PhaseId.ts";
import type { WorkflowId } from "../workflow/WorkflowId.ts";
import type { PhaseType } from "./PhaseType.ts";

export type ChangePhaseRequest = {
  id: PhaseId;
  workflowId: WorkflowId;
  from: PhaseType;
  to: PhaseType;
};
