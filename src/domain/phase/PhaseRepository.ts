import type { PhaseId } from "./PhaseId.ts";
import type { WorkflowId } from "../workflow/WorkflowId.ts";
import type { PhaseType } from "./PhaseType.ts";

export interface PhaseRepository {
  changePhase(
    id: PhaseId,
    workflowId: WorkflowId,
    from: PhaseType,
    to: PhaseType,
  ): void;
}