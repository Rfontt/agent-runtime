import type { AdvancePhaseCommand } from "../../../../src/application/phase/command/AdvancePhaseCommand.ts";
import type { AdvancePhaseCommandResult } from "../../../../src/application/phase/command/AdvancePhaseCommandResult.ts";
import { WorkflowId } from "../../../../src/domain/workflow/WorkflowId.ts";
import { Workflow } from "../../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../../src/domain/phase/Phase.ts";
import { PhaseId } from "../../../../src/domain/phase/PhaseId.ts";

export const EXISTING_WORKFLOW_ID = new WorkflowId("a1b2c3d4-e5f6-4890-abcd-ef1234567890");
export const NEW_PHASE_UUID = "d4e5f6a7-b8c9-4012-defa-234567890123";

const GRILLING_PHASE_ID = "550e8400-e29b-41d4-a716-446655440002";
const PLANNING_PHASE_ID = "550e8400-e29b-41d4-a716-446655440003";
const IMPLEMENTING_PHASE_ID = "550e8400-e29b-41d4-a716-446655440004";

const aGrillingResult = (): Record<string, unknown> => ({
  schemaVersion: 1,
  answers: [{ questionId: "is_new", answer: "new" }],
});

const aPlanningResult = (): Record<string, unknown> => ({
  target: { root: "src", baseCommit: "f59a8c8" },
  steps: [],
});

export const anAdvancePhaseCommand = (): AdvancePhaseCommand => ({
  workflowId: EXISTING_WORKFLOW_ID,
});

export const anAdvancePhaseCommandResult = (): AdvancePhaseCommandResult => ({
  workflowId: EXISTING_WORKFLOW_ID,
  phaseId: new PhaseId(NEW_PHASE_UUID),
  phaseType: "PLANNING",
  state: "IN_PROGRESS",
});

export const anAdvancePhaseToImplementingCommandResult = (): AdvancePhaseCommandResult => ({
  workflowId: EXISTING_WORKFLOW_ID,
  phaseId: new PhaseId(NEW_PHASE_UUID),
  phaseType: "IMPLEMENTING",
  state: "IN_PROGRESS",
});

export const aWorkflowWithoutPhases = (): Workflow =>
  new Workflow(EXISTING_WORKFLOW_ID, "existing workflow", [], "IN_PROGRESS");

export const aWorkflowWithApprovedGrilling = (): Workflow =>
  new Workflow(
    EXISTING_WORKFLOW_ID,
    "existing workflow",
    [new Phase(new PhaseId(GRILLING_PHASE_ID), "GRILLING", "APPROVED", aGrillingResult())],
    "IN_PROGRESS",
  );

export const aWorkflowWithCompletedGrilling = (): Workflow =>
  new Workflow(
    EXISTING_WORKFLOW_ID,
    "existing workflow",
    [new Phase(new PhaseId(GRILLING_PHASE_ID), "GRILLING", "COMPLETED", aGrillingResult())],
    "IN_PROGRESS",
  );

export const aWorkflowWithApprovedGrillingAndPlanning = (): Workflow =>
  new Workflow(
    EXISTING_WORKFLOW_ID,
    "existing workflow",
    [
      new Phase(new PhaseId(GRILLING_PHASE_ID), "GRILLING", "APPROVED", aGrillingResult()),
      new Phase(new PhaseId(PLANNING_PHASE_ID), "PLANNING", "APPROVED", aPlanningResult()),
    ],
    "IN_PROGRESS",
  );

export const aWorkflowWithGrillingInProgress = (): Workflow =>
  new Workflow(
    EXISTING_WORKFLOW_ID,
    "existing workflow",
    [new Phase(new PhaseId(GRILLING_PHASE_ID), "GRILLING", "IN_PROGRESS", aGrillingResult())],
    "IN_PROGRESS",
  );

export const aWorkflowWithApprovedImplementing = (): Workflow =>
  new Workflow(
    EXISTING_WORKFLOW_ID,
    "existing workflow",
    [new Phase(new PhaseId(IMPLEMENTING_PHASE_ID), "IMPLEMENTING", "APPROVED")],
    "IN_PROGRESS",
  );

export const aWorkflowSavedWithPlanningInProgress = (): Workflow =>
  new Workflow(
    EXISTING_WORKFLOW_ID,
    "existing workflow",
    [
      new Phase(new PhaseId(GRILLING_PHASE_ID), "GRILLING", "APPROVED", aGrillingResult()),
      new Phase(new PhaseId(NEW_PHASE_UUID), "PLANNING", "IN_PROGRESS"),
    ],
    "IN_PROGRESS",
  );