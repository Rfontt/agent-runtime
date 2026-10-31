import type { ReworkPhaseCommand } from "../../../../src/application/phase/command/ReworkPhaseCommand.ts";
import type { ReworkPhaseCommandResult } from "../../../../src/application/phase/command/ReworkPhaseCommandResult.ts";
import { WorkflowId } from "../../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../src/domain/phase/PhaseId.ts";
import { Workflow } from "../../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../../src/domain/phase/Phase.ts";

export const REPROVED_WORKFLOW_ID = new WorkflowId("b2c3d4e5-f6a7-4901-bcde-f12345678901");
export const REPROVED_PHASE_ID = new PhaseId("c3d4e5f6-a7b8-4012-cdef-123456789012");
export const STORED_FEEDBACK = "endpoint_errors is missing the 404 entry";

export const aWorkflowWithReprovedPhase = (): Workflow =>
  new Workflow(
    REPROVED_WORKFLOW_ID,
    "test prompt",
    [new Phase(REPROVED_PHASE_ID, "GRILLING", "REPROVED", { schemaVersion: 1 }, STORED_FEEDBACK)],
    "IN_PROGRESS",
  );

export const aWorkflowWithApprovedPhase = (): Workflow =>
  new Workflow(
    REPROVED_WORKFLOW_ID,
    "test prompt",
    [new Phase(REPROVED_PHASE_ID, "GRILLING", "APPROVED")],
    "IN_PROGRESS",
  );

export const aReworkPhaseCommand = (): ReworkPhaseCommand => ({
  workflowId: REPROVED_WORKFLOW_ID,
});

export const aReworkPhaseCommandResult = (): ReworkPhaseCommandResult => ({
  workflowId: REPROVED_WORKFLOW_ID,
  phaseId: REPROVED_PHASE_ID,
  previousState: "REPROVED",
  newState: "IN_PROGRESS",
  feedback: STORED_FEEDBACK,
});