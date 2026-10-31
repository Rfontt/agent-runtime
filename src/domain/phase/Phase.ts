import type { PhaseId } from "./PhaseId.ts";
import type { PhaseType } from "./PhaseType.ts";
import type { PhaseState } from "./PhaseState.ts";

export class Phase {
  readonly id: PhaseId;
  readonly type: PhaseType;
  readonly state: PhaseState;
  readonly result?: Record<string, unknown>;
  readonly feedback?: string;

  constructor(
    id: PhaseId,
    type: PhaseType,
    state: PhaseState,
    result?: Record<string, unknown>,
    feedback?: string,
  ) {
    this.id = id;
    this.type = type;
    this.state = state;
    this.result = result;
    this.feedback = feedback;
  }

  submit(): Phase {
    if (this.state !== "IN_PROGRESS") {
      throw new Error("Cannot submit phase: phase is not in progress");
    }

    if (this.result === undefined) {
      throw new Error("Cannot submit phase: result is required");
    }

    return new Phase(this.id, this.type, "AWAITING_APPROVAL", this.result, this.feedback);
  }

  approve(): Phase {
    if (this.state !== "AWAITING_APPROVAL") {
      throw new Error("Cannot approve phase: phase is not awaiting approval");
    }

    return new Phase(this.id, this.type, "APPROVED", this.result, this.feedback);
  }

  reject(feedback: string): Phase {
    if (this.state !== "AWAITING_APPROVAL") {
      throw new Error("Cannot reject phase: phase is not awaiting approval");
    }

    if (feedback.trim() === "") {
      throw new Error("Cannot reject phase: feedback is required");
    }

    return new Phase(this.id, this.type, "REPROVED", this.result, feedback);
  }

  rework(): Phase {
    if (this.state !== "REPROVED") {
      throw new Error("Cannot rework phase: phase is not reproved");
    }

    return new Phase(this.id, this.type, "IN_PROGRESS", this.result, this.feedback);
  }

  withResult(result: Record<string, unknown>): Phase {
    if (this.state !== "IN_PROGRESS") {
      throw new Error("Cannot set result: phase is not in progress");
    }

    return new Phase(this.id, this.type, this.state, result, this.feedback);
  }
}
