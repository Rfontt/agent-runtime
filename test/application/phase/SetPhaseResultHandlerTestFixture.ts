import type { SetPhaseResultCommand } from "../../../src/application/phase/SetPhaseResultCommand.ts";
import type { SetPhaseResultResult } from "../../../src/application/phase/SetPhaseResultResult.ts";
import type { SetPhaseResultRequest } from "../../../src/domain/phase/SetPhaseResultRequest.ts";
import type { PhaseResult } from "../../../src/domain/phase/PhaseResult.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";

export const WORKFLOW_ID = new WorkflowId("e5f6a7b8-c9d0-4234-efab-345678901234");
export const IN_PROGRESS_PHASE_ID = new PhaseId("f6a7b8c9-d0e1-4345-fabc-456789012345");

export const aGrillMeResult = (): Record<string, unknown> => ({
  schemaVersion: 1,
  answers: [
    {
      questionId: "is_new",
      question: "Is this a new workflow?",
      answer: "new",
    },
  ],
});

export const aSetPhaseResultCommand = (): SetPhaseResultCommand => ({
  phaseId: IN_PROGRESS_PHASE_ID,
  workflowId: WORKFLOW_ID,
  result: aGrillMeResult(),
});

export const aSetPhaseResultRequest = (): SetPhaseResultRequest => ({
  phaseId: IN_PROGRESS_PHASE_ID,
  workflowId: WORKFLOW_ID,
  result: aGrillMeResult(),
});

export const aPhaseResult = (): PhaseResult => ({
  phaseId: IN_PROGRESS_PHASE_ID,
  workflowId: WORKFLOW_ID,
  state: "IN_PROGRESS",
});

export const aSetPhaseResultResult = (): SetPhaseResultResult => ({
  phaseId: IN_PROGRESS_PHASE_ID,
  workflowId: WORKFLOW_ID,
  state: "IN_PROGRESS",
});
