import { CreateWorkflowHandler } from "../../../../src/application/workflow/command/CreateWorkflowHandler.ts";
import type { CreateWorkflowCommand } from "../../../../src/application/workflow/command/CreateWorkflowCommand.ts";
import type { CreateWorkflowResult } from "../../../../src/application/workflow/command/CreateWorkflowResult.ts";
import { WorkflowId } from "../../../../src/domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../../../src/domain/phase/PhaseId.ts";

const WORKFLOW_UUID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";
const PHASE_UUID = "b2c3d4e5-f6a7-4901-bcde-f12345678901";

export const aCreateWorkflowCommand = (): CreateWorkflowCommand => ({
  prompt: "test prompt",
});

export const aCreateWorkflowResult = (): CreateWorkflowResult => ({
  workflowId: new WorkflowId(WORKFLOW_UUID),
  phaseId: new PhaseId(PHASE_UUID),
  phaseType: "GRILLING",
  state: "IN_PROGRESS",
});