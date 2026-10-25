import type { PhaseId } from "./PhaseId.ts";
import type { WorkflowId } from "../workflow/WorkflowId.ts";
import type { PhaseType } from "./PhaseType.ts";

export type PhaseResult = {
  phaseId: PhaseId;
  workflowId: WorkflowId;
  state: string;
};

export interface PhaseRepository {
  changePhase(
    id: PhaseId,
    workflowId: WorkflowId,
    from: PhaseType,
    to: PhaseType,
  ): void;

  setResult(
    phaseId: PhaseId,
    workflowId: WorkflowId,
    result: Record<string, unknown>,
  ): PhaseResult;
}