import type { ApprovePhaseCommand } from "../../../src/application/phase/ApprovePhaseCommand.ts";
import type { ApprovePhaseResult } from "../../../src/application/phase/ApprovePhaseResult.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";

export const WORKFLOW_ID = new WorkflowId("b2c3d4e5-f6a7-4901-bcde-f12345678901");
export const IN_PROGRESS_PHASE_ID = new PhaseId("c3d4e5f6-a7b8-4012-cdef-123456789012");

export const aWorkflowWithInProgressPhase = (): Workflow => {
  const workflow = new Workflow(WORKFLOW_ID, "test prompt", [], "IN_PROGRESS");
  const phase = new Phase(IN_PROGRESS_PHASE_ID, "GRILLING", "IN_PROGRESS");
  return workflow.addPhase(phase);
};

export const aWorkflowWithApprovedPhase = (): Workflow => {
  const workflow = new Workflow(WORKFLOW_ID, "test prompt", [], "IN_PROGRESS");
  const phase = new Phase(IN_PROGRESS_PHASE_ID, "GRILLING", "APPROVED");
  return workflow.addPhase(phase);
};

export const anApprovePhaseCommand = (): ApprovePhaseCommand => ({
  workflowId: WORKFLOW_ID,
});

export const anApprovePhaseResult = (): ApprovePhaseResult => ({
  workflowId: WORKFLOW_ID,
  phaseId: IN_PROGRESS_PHASE_ID,
  previousState: "IN_PROGRESS",
  newState: "APPROVED",
});