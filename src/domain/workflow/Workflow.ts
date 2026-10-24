import { WorkflowId } from "./WorkflowId.ts";
import type { WorkflowState } from "./WorkflowState.ts";
import type { Phase } from "../phase/Phase.ts";

export class Workflow {
  readonly id: WorkflowId;
  readonly prompt: string;
  readonly phases: Phase[];
  readonly state: WorkflowState;

  constructor(
    id: WorkflowId,
    prompt: string,
    phases: Phase[],
    state: WorkflowState,
  ) {
    this.id = id;
    this.prompt = prompt;
    this.phases = phases;
    this.state = state;
  }

  static start(prompt: string): Workflow {
    const id = new WorkflowId(crypto.randomUUID());
    return new Workflow(id, prompt, [], "IN_PROGRESS");
  }

  addPhase(phase: Phase): Workflow {
    return new Workflow(this.id, this.prompt, [...this.phases, phase], this.state);
  }
}