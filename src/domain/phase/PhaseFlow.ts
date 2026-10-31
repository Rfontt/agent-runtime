import type { PhaseType } from "./PhaseType.ts";

const ALLOWED_TRANSITIONS: Record<PhaseType, readonly PhaseType[]> = {
  GRILLING: ["PLANNING"],
  PLANNING: ["IMPLEMENTING"],
  IMPLEMENTING: [],
};

export const canTransition = (from: PhaseType, to: PhaseType): boolean =>
  ALLOWED_TRANSITIONS[from].includes(to);

const NEXT_PHASE: Record<PhaseType, PhaseType | null> = {
  GRILLING: "PLANNING",
  PLANNING: "IMPLEMENTING",
  IMPLEMENTING: null,
};

export const nextPhaseType = (from: PhaseType): PhaseType | null =>
  NEXT_PHASE[from];