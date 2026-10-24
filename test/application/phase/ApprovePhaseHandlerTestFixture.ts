import type { ApprovePhaseCommand } from "../../../src/application/phase/ApprovePhaseCommand.ts";
import { ApprovePhaseHandler } from "../../../src/application/phase/ApprovePhaseHandler.ts";
import { InMemoryWorkflowRepository } from "../fakes/InMemoryWorkflowRepository.ts";
import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";

const WORKFLOW_WITH_PHASE_ID = new WorkflowId("b2c3d4e5-f6a7-4901-bcde-f12345678901");
const IN_PROGRESS_PHASE_ID = new PhaseId("c3d4e5f6-a7b8-4012-cdef-123456789012");

export const aWorkflowWithInProgressPhase = (): Workflow => {
  const workflow = new Workflow(WORKFLOW_WITH_PHASE_ID, "test prompt", [], "IN_PROGRESS");
  const phase = new Phase(IN_PROGRESS_PHASE_ID, "GRILLING", "IN_PROGRESS");
  return workflow.addPhase(phase);
};

export const aWorkflowWithApprovedPhase = (): Workflow => {
  const workflow = new Workflow(WORKFLOW_WITH_PHASE_ID, "test prompt", [], "IN_PROGRESS");
  const phase = new Phase(IN_PROGRESS_PHASE_ID, "GRILLING", "APPROVED");
  return workflow.addPhase(phase);
};

export const anApprovePhaseCommand = ({
  workflowId = WORKFLOW_WITH_PHASE_ID,
}: {
  workflowId?: WorkflowId;
} = {}): ApprovePhaseCommand => ({
  workflowId,
});

export const anApprovePhaseHandlerWithInProgressPhase = (): ApprovePhaseHandler => {
  const repository = new InMemoryWorkflowRepository();
  repository.save(aWorkflowWithInProgressPhase());

  return new ApprovePhaseHandler(repository);
};

export const anApprovePhaseHandlerWithApprovedPhase = (): ApprovePhaseHandler => {
  const repository = new InMemoryWorkflowRepository();
  repository.save(aWorkflowWithApprovedPhase());

  return new ApprovePhaseHandler(repository);
};

export const anApprovePhaseHandlerEmpty = (): ApprovePhaseHandler =>
  new ApprovePhaseHandler(new InMemoryWorkflowRepository());