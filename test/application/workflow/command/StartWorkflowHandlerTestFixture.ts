import { StartWorkflowHandler } from "../../../../src/application/workflow/command/StartWorkflowHandler.ts";
import type { StartWorkflowCommand } from "../../../../src/application/workflow/command/StartWorkflowCommand.ts";
import type { StartWorkflowCommandResult } from "../../../../src/application/workflow/command/StartWorkflowCommandResult.ts";
import { WorkflowId } from "../../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../src/domain/phase/PhaseId.ts";

const WORKFLOW_UUID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";
const PHASE_UUID = "b2c3d4e5-f6a7-4901-bcde-f12345678901";

export const aStartWorkflowCommand = (): StartWorkflowCommand => ({
  prompt: "test prompt",
});

export const aStartWorkflowCommandResult = (): StartWorkflowCommandResult => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phaseId: new PhaseId(PHASE_UUID),
  phaseType: "GRILLING",
  state: "IN_PROGRESS",
});