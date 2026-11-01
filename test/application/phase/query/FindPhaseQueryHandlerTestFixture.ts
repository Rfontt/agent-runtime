import type { FindPhaseQuery } from "../../../../src/application/phase/query/FindPhaseQuery.ts";
import type { FindPhaseQueryProjection } from "../../../../src/application/phase/query/FindPhaseQueryProjection.ts";
import { WorkflowId } from "../../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../src/domain/phase/PhaseId.ts";
import { Workflow } from "../../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../../src/domain/phase/Phase.ts";

export const GRILLING_WORKFLOW_ID = new WorkflowId("a1b2c3d4-e5f6-4890-abcd-ef1234567890");
export const GRILLING_PHASE_ID = new PhaseId("b2c3d4e5-f6a7-4901-bcde-f12345678901");
export const REPROVED_PHASE_ID = new PhaseId("c3d4e5f6-a7b8-4902-cdef-123456789012");
export const UNKNOWN_PHASE_ID = new PhaseId("d4e5f6a7-b8c9-0123-defa-234567890123");
export const REJECTION_FEEDBACK = "endpoint_errors is missing the 404 entry";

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

export const aWorkflowWithGrillingPhase = (): Workflow =>
  new Workflow(
    GRILLING_WORKFLOW_ID,
    "add a product endpoint",
    [new Phase(GRILLING_PHASE_ID, "GRILLING", "AWAITING_APPROVAL", aGrillMeResult())],
    "IN_PROGRESS",
  );

export const aWorkflowWithReprovedPhase = (): Workflow =>
  new Workflow(
    GRILLING_WORKFLOW_ID,
    "add a product endpoint",
    [new Phase(REPROVED_PHASE_ID, "GRILLING", "REPROVED", aGrillMeResult(), REJECTION_FEEDBACK)],
    "IN_PROGRESS",
  );

export const aWorkflowWithInProgressPhase = (): Workflow =>
  new Workflow(
    GRILLING_WORKFLOW_ID,
    "add a product endpoint",
    [new Phase(GRILLING_PHASE_ID, "GRILLING", "IN_PROGRESS")],
    "IN_PROGRESS",
  );

export const aFindPhaseQuery = (): FindPhaseQuery => ({
  workflowId: GRILLING_WORKFLOW_ID,
  phaseId: GRILLING_PHASE_ID,
});

export const anUnknownPhaseQuery = (): FindPhaseQuery => ({
  workflowId: GRILLING_WORKFLOW_ID,
  phaseId: UNKNOWN_PHASE_ID,
});

export const aFindPhaseQueryForReprovedPhase = (): FindPhaseQuery => ({
  workflowId: GRILLING_WORKFLOW_ID,
  phaseId: REPROVED_PHASE_ID,
});

export const aFindPhaseProjection = (): FindPhaseQueryProjection => ({
  workflowId: GRILLING_WORKFLOW_ID,
  phase: {
    phaseId: GRILLING_PHASE_ID,
    phaseType: "GRILLING",
    state: "AWAITING_APPROVAL",
    result: aGrillMeResult(),
  },
});

export const aFindPhaseProjectionForReprovedPhase = (): FindPhaseQueryProjection => ({
  workflowId: GRILLING_WORKFLOW_ID,
  phase: {
    phaseId: REPROVED_PHASE_ID,
    phaseType: "GRILLING",
    state: "REPROVED",
    result: aGrillMeResult(),
    feedback: REJECTION_FEEDBACK,
  },
});

export const aFindPhaseProjectionForUntouchedPhase = (): FindPhaseQueryProjection => ({
  workflowId: GRILLING_WORKFLOW_ID,
  phase: {
    phaseId: GRILLING_PHASE_ID,
    phaseType: "GRILLING",
    state: "IN_PROGRESS",
  },
});
