import type { AddPhaseCommand } from "../../../../src/application/phase/command/AddPhaseCommand.ts";
import type { AddPhaseCommandResult } from "../../../../src/application/phase/command/AddPhaseCommandResult.ts";
import { WorkflowId } from "../../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../src/domain/phase/PhaseId.ts";
import { Workflow } from "../../../../src/domain/workflow/Workflow.ts";

export const EXISTING_WORKFLOW_ID = new WorkflowId("a1b2c3d4-e5f6-4890-abcd-ef1234567890");
const PHASE_UUID = "d4e5f6a7-b8c9-4012-defa-234567890123";

export const aWorkflowInProgress = (): Workflow =>
  new Workflow(EXISTING_WORKFLOW_ID, "existing workflow", [], "IN_PROGRESS");

export const anAddPhaseCommand = (): AddPhaseCommand => ({
  workflowId: EXISTING_WORKFLOW_ID,
  phaseType: "PLANNING",
});

export const anAddPhaseCommandResult = (): AddPhaseCommandResult => ({
  workflowId: EXISTING_WORKFLOW_ID,
  phaseId: new PhaseId(PHASE_UUID),
  phaseType: "PLANNING",
  state: "IN_PROGRESS",
});