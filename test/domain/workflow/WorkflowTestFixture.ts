import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import type { WorkflowState } from "../../../src/domain/workflow/WorkflowState.ts";

const WORKFLOW_ID = "550e8400-e29b-41d4-a716-446655440001";
const PHASE_ID = "550e8400-e29b-41d4-a716-446655440002";

export const aWorkflowId = (value = WORKFLOW_ID): WorkflowId =>
  new WorkflowId(value);

export const aWorkflowStarted = (prompt = "test prompt"): Workflow =>
  Workflow.start(prompt);

export const aPhase = (): Phase =>
  new Phase(new PhaseId(PHASE_ID), "GRILLING", "AWAITING_APPROVAL");

export const aWorkflowWithPhase = (): Workflow =>
  aWorkflowStarted().addPhase(aPhase());

export const aWorkflow = ({
  id = aWorkflowId(),
  prompt = "test prompt",
  phases = [] as Phase[],
  state = "IN_PROGRESS" as WorkflowState,
}: {
  id?: WorkflowId;
  prompt?: string;
  phases?: Phase[];
  state?: WorkflowState;
} = {}): Workflow => new Workflow(id, prompt, phases, state);