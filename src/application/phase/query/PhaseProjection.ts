import type { PhaseId } from "../../../domain/phase/PhaseId.ts";
import type { PhaseType } from "../../../domain/phase/PhaseType.ts";
import type { PhaseState } from "../../../domain/phase/PhaseState.ts";

export type PhaseProjection = {
  phaseId: PhaseId;
  phaseType: PhaseType;
  state: PhaseState;
  result?: Record<string, unknown>;
  feedback?: string;
};
