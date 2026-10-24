import { WorkflowId } from "./WorkflowId.ts";
import type { WorkflowState } from "./WorkflowState.ts";
import type { Phase } from "../phase/Phase.ts";
import type { PhaseId } from "../phase/PhaseId.ts";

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
    const lastPhase = this.phases[this.phases.length - 1];
    if (lastPhase !== undefined && lastPhase.state !== "COMPLETED" && lastPhase.state !== "APPROVED") {
      throw new Error("Cannot add phase: last phase is not concluded");
    }
    return new Workflow(this.id, this.prompt, [...this.phases, phase], this.state);
  }

  replacePhase(phaseId: PhaseId, newPhase: Phase): Workflow {
    const updatedPhases = this.phases.map(
      (phase) => (phase.id.equals(phaseId) ? newPhase : phase),
    );
    return new Workflow(this.id, this.prompt, updatedPhases, this.state);
  }
}