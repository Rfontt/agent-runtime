import type { PhaseId } from "./PhaseId.ts";
import type { PhaseType } from "./PhaseType.ts";
import type { PhaseState } from "./PhaseState.ts";

export class Phase {
  readonly id: PhaseId;
  readonly type: PhaseType;
  readonly state: PhaseState;

  constructor(id: PhaseId, type: PhaseType, state: PhaseState) {
    this.id = id;
    this.type = type;
    this.state = state;
  }

  approve(): Phase {
    return new Phase(this.id, this.type, "APPROVED");
  }
}