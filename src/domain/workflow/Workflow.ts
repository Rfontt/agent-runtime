import { WorkflowId } from "./WorkflowId.ts";
import type { WorkflowState } from "./WorkflowState.ts";
import type { Phase } from "../phase/Phase.ts";
import { canTransition } from "../phase/PhaseFlow.ts";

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

    if (lastPhase !== undefined) {
      if (lastPhase.state !== "COMPLETED" && lastPhase.state !== "APPROVED") {
        throw new Error("Cannot add phase: last phase is not concluded");
      }

      if (!canTransition(lastPhase.type, phase.type)) {
        throw new Error(
          `Cannot add phase: ${lastPhase.type} does not transition to ${phase.type}`,
        );
      }
    }

    return new Workflow(this.id, this.prompt, [...this.phases, phase], this.state);
  }

  approveLastPhase(): Workflow {
    const lastPhase = this.phases[this.phases.length - 1];

    if (lastPhase === undefined) {
      throw new Error("Cannot approve phase: no phase exists");
    }

    const approvedPhase = lastPhase.approve();
    const updatedPhases = [...this.phases.slice(0, -1), approvedPhase];
    return new Workflow(this.id, this.prompt, updatedPhases, this.state);
  }

  rejectLastPhase(feedback: string): Workflow {
    const lastPhase = this.phases[this.phases.length - 1];

    if (lastPhase === undefined) {
      throw new Error("Cannot reject phase: no phase exists");
    }

    const rejectedPhase = lastPhase.reject(feedback);
    const updatedPhases = [...this.phases.slice(0, -1), rejectedPhase];
    return new Workflow(this.id, this.prompt, updatedPhases, this.state);
  }

  reworkLastPhase(): Workflow {
    const lastPhase = this.phases[this.phases.length - 1];

    if (lastPhase === undefined) {
      throw new Error("Cannot rework phase: no phase exists");
    }

    const reworkedPhase = lastPhase.rework();
    const updatedPhases = [...this.phases.slice(0, -1), reworkedPhase];
    return new Workflow(this.id, this.prompt, updatedPhases, this.state);
  }
}
