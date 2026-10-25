import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import type { PhaseType } from "../../../src/domain/phase/PhaseType.ts";
import type { PhaseState } from "../../../src/domain/phase/PhaseState.ts";

const PHASE_ID = "660e8400-e29b-41d4-a716-446655440001";

export const GRILLING_PHASE_ID = new PhaseId("c3d4e5f6-a7b8-9012-cdef-123456789012");
export const PLANNING_PHASE_ID = new PhaseId("d4e5f6a7-b8c9-0123-defa-234567890123");

export const aPhaseId = (value = PHASE_ID): PhaseId => new PhaseId(value);

export const aPhase = (): Phase =>
  new Phase(aPhaseId(), "GRILLING", "AWAITING_APPROVAL");

export const aPhaseWithParams = ({
  id = aPhaseId(),
  type = "GRILLING" as PhaseType,
  state = "AWAITING_APPROVAL" as PhaseState,
  result = undefined as Record<string, unknown> | undefined,
}: {
  id?: PhaseId;
  type?: PhaseType;
  state?: PhaseState;
  result?: Record<string, unknown>;
} = {}): Phase => new Phase(id, type, state, result);