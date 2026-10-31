import type { ApprovePhaseCommand } from "../../../../src/application/phase/command/ApprovePhaseCommand.ts";
import type { ApprovePhaseCommandResult } from "../../../../src/application/phase/command/ApprovePhaseCommandResult.ts";
import { WorkflowId } from "../../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../src/domain/phase/PhaseId.ts";
import { Workflow } from "../../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../../src/domain/phase/Phase.ts";

export const WORKFLOW_ID = new WorkflowId("b2c3d4e5-f6a7-4901-bcde-f12345678901");
export const AWAITING_PHASE_ID = new PhaseId("c3d4e5f6-a7b8-4012-cdef-123456789012");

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

export const anApprovePhaseCommand = (): ApprovePhaseCommand => ({
  workflowId: WORKFLOW_ID,
});

export const anApprovePhaseCommandResult = (): ApprovePhaseCommandResult => ({
  workflowId: WORKFLOW_ID,
  phaseId: AWAITING_PHASE_ID,
  previousState: "AWAITING_APPROVAL",
  newState: "APPROVED",
});
