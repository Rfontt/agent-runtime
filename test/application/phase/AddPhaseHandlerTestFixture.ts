import type { AddPhaseCommand } from "../../../src/application/phase/AddPhaseCommand.ts";
import type { PhaseType } from "../../../src/domain/phase/PhaseType.ts";
import { AddPhaseHandler } from "../../../src/application/phase/AddPhaseHandler.ts";
import { InMemoryWorkflowRepository } from "../fakes/InMemoryWorkflowRepository.ts";
import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";

const EXISTING_WORKFLOW_ID = new WorkflowId("a1b2c3d4-e5f6-4890-abcd-ef1234567890");

export const aWorkflowInProgress = (): Workflow =>
  new Workflow(EXISTING_WORKFLOW_ID, "existing workflow", [], "IN_PROGRESS");

export const anAddPhaseCommand = ({
  workflowId = EXISTING_WORKFLOW_ID,
  phaseType = "PLANNING" as PhaseType,
}: {
  workflowId?: WorkflowId;
  phaseType?: PhaseType;
} = {}): AddPhaseCommand => ({
  workflowId,
  phaseType,
});

export const anAddPhaseHandlerWithWorkflow = (): AddPhaseHandler => {
  const repository = new InMemoryWorkflowRepository();
  repository.save(aWorkflowInProgress());

  return new AddPhaseHandler(repository);
};

export const anAddPhaseHandlerEmpty = (): AddPhaseHandler =>
  new AddPhaseHandler(new InMemoryWorkflowRepository());