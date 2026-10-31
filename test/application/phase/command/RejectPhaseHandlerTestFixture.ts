import type { RejectPhaseCommand } from "../../../../src/application/phase/command/RejectPhaseCommand.ts";
import type { RejectPhaseCommandResult } from "../../../../src/application/phase/command/RejectPhaseCommandResult.ts";
import { WorkflowId } from "../../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../src/domain/phase/PhaseId.ts";
import { Workflow } from "../../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../../src/domain/phase/Phase.ts";

export const WORKFLOW_ID = new WorkflowId("b2c3d4e5-f6a7-4901-bcde-f12345678901");
export const AWAITING_PHASE_ID = new PhaseId("c3d4e5f6-a7b8-4012-cdef-123456789012");
export const REJECTION_FEEDBACK = "endpoint_errors is missing the 404 entry";

export const aWorkflowWithAwaitingApprovalPhase = (): Workflow =>
  new Workflow(
    WORKFLOW_ID,
    "test prompt",
    [new Phase(AWAITING_PHASE_ID, "GRILLING", "AWAITING_APPROVAL", { schemaVersion: 1 })],
    "IN_PROGRESS",
  );

export const aWorkflowWithApprovedPhase = (): Workflow =>
  new Workflow(
    WORKFLOW_ID,
    "test prompt",
    [new Phase(AWAITING_PHASE_ID, "GRILLING", "APPROVED")],
    "IN_PROGRESS",
  );

export const aRejectPhaseCommand = (): RejectPhaseCommand => ({
  workflowId: WORKFLOW_ID,
  feedback: REJECTION_FEEDBACK,
});

export const aRejectPhaseCommandResult = (): RejectPhaseCommandResult => ({
  workflowId: WORKFLOW_ID,
  phaseId: AWAITING_PHASE_ID,
  previousState: "AWAITING_APPROVAL",
  newState: "REPROVED",
  feedback: REJECTION_FEEDBACK,
});
