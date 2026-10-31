import { Workflow } from "../../domain/workflow/Workflow.ts";
import { WorkflowId } from "../../domain/workflow/WorkflowId.ts";
import { Phase } from "../../domain/phase/Phase.ts";
import { PhaseId } from "../../domain/phase/PhaseId.ts";
import type { PhaseType } from "../../domain/phase/PhaseType.ts";
import type { PhaseState } from "../../domain/phase/PhaseState.ts";
import type { WorkflowState } from "../../domain/workflow/WorkflowState.ts";

type WorkflowJSON = {
  id: string;
  prompt: string;
  phases: PhaseJSON[];
  state: WorkflowState;
};

type PhaseJSON = {
  id: string;
  type: PhaseType;
  state: PhaseState;
  result?: Record<string, unknown>;
  feedback?: string;
};

export const toJSON = (workflow: Workflow): WorkflowJSON => ({
  id: workflow.id.value,
  prompt: workflow.prompt,
  phases: workflow.phases.map(phaseToJSON),
  state: workflow.state,
});

const phaseToJSON = (phase: Phase): PhaseJSON => ({
  id: phase.id.value,
  type: phase.type,
  state: phase.state,
  result: phase.result,
  feedback: phase.feedback,
});

export const fromJSON = (json: WorkflowJSON): Workflow => {
  const id = new WorkflowId(json.id);
  const phases = json.phases.map(phaseFromJSON);
  return new Workflow(id, json.prompt, phases, json.state);
};

const phaseFromJSON = (json: PhaseJSON): Phase => {
  const id = new PhaseId(json.id);
  return new Phase(id, json.type, json.state, json.result, json.feedback);
};
