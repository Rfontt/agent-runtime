import type { PhaseId } from "./PhaseId.ts";
import type { PhaseType } from "./PhaseType.ts";
import type { PhaseState } from "./PhaseState.ts";

export class Phase {
  readonly id: PhaseId;
  readonly type: PhaseType;
  readonly state: PhaseState;
  readonly result?: Record<string, unknown>;

  constructor(id: PhaseId, type: PhaseType, state: PhaseState, result?: Record<string, unknown>) {
    this.id = id;
    this.type = type;
    this.state = state;
    this.result = result;
  }

  approve(): Phase {
    return new Phase(this.id, this.type, "APPROVED", this.result);
  }

  withResult(result: Record<string, unknown>): Phase {
    return new Phase(this.id, this.type, this.state, result);
  }
}