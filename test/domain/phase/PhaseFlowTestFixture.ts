import type { PhaseType } from "../../../src/domain/phase/PhaseType.ts";

export const GRILLING_PHASE_TYPE: PhaseType = "GRILLING";
export const PLANNING_PHASE_TYPE: PhaseType = "PLANNING";
export const IMPLEMENTING_PHASE_TYPE: PhaseType = "IMPLEMENTING";
export const RETIRED_REVIEWING_PHASE_TYPE = "REVIEWING" as PhaseType;

export const NEXT_TYPE_AFTER_GRILLING: PhaseType = "PLANNING";
export const NEXT_TYPE_AFTER_PLANNING: PhaseType = "IMPLEMENTING";
export const NO_NEXT_TYPE: PhaseType | null = null;