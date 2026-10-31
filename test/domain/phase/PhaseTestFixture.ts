import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";

export const GRILLING_PHASE_ID = new PhaseId("c3d4e5f6-a7b8-9012-cdef-123456789012");
export const PLANNING_PHASE_ID = new PhaseId("d4e5f6a7-b8c9-0123-defa-234567890123");
export const REJECTION_FEEDBACK = "endpoint_errors is missing the 404 entry";

export const aGrillMeResult = (): Record<string, unknown> => ({
  schemaVersion: 1,
  answers: [
    {
      questionId: "is_new",
      question: "Is this a new workflow?",
      answer: "new",
    },
  ],
});

export const aPhase = (): Phase =>
  new Phase(GRILLING_PHASE_ID, "GRILLING", "AWAITING_APPROVAL");

export const aPhaseWithResult = (): Phase =>
  new Phase(GRILLING_PHASE_ID, "GRILLING", "AWAITING_APPROVAL", aGrillMeResult());

export const anInProgressPhase = (): Phase =>
  new Phase(GRILLING_PHASE_ID, "GRILLING", "IN_PROGRESS");

export const anInProgressPhaseWithResult = (): Phase =>
  new Phase(GRILLING_PHASE_ID, "GRILLING", "IN_PROGRESS", aGrillMeResult());

export const anApprovedPhaseWithResult = (): Phase =>
  new Phase(GRILLING_PHASE_ID, "GRILLING", "APPROVED", aGrillMeResult());

export const aReprovedPhaseWithResult = (): Phase =>
  new Phase(
    GRILLING_PHASE_ID,
    "GRILLING",
    "REPROVED",
    aGrillMeResult(),
    REJECTION_FEEDBACK,
  );

export const aReworkedPhase = (): Phase =>
  new Phase(
    GRILLING_PHASE_ID,
    "GRILLING",
    "IN_PROGRESS",
    aGrillMeResult(),
    REJECTION_FEEDBACK,
  );
