import type { ChangePhaseRequest } from "./ChangePhaseRequest.ts";
import type { PhaseResult } from "./PhaseResult.ts";
import type { SetPhaseResultRequest } from "./SetPhaseResultRequest.ts";

export interface PhaseRepository {
  changePhase(request: ChangePhaseRequest): void;

  setResult(request: SetPhaseResultRequest): PhaseResult;
}
