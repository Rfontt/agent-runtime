import type { PhaseResult } from "./PhaseResult.ts";
import type { SetPhaseResultRequest } from "./SetPhaseResultRequest.ts";

export interface PhaseRepository {
  setResult(request: SetPhaseResultRequest): PhaseResult;
}
