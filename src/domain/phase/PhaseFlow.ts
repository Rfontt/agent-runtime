import type { PhaseType } from "./PhaseType.ts";

const ALLOWED_TRANSITIONS: Record<PhaseType, readonly PhaseType[]> = {
  GRILLING: ["PLANNING"],
  PLANNING: ["REVIEWING"],
  REVIEWING: ["IMPLEMENTING"],
  IMPLEMENTING: [],
};

export const canTransition = (from: PhaseType, to: PhaseType): boolean =>
  ALLOWED_TRANSITIONS[from].includes(to);
