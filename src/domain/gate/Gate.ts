import type { Capability } from "../capabilities/Capability.ts";
import type { Phase } from "../phase/Phase.ts";
import type { GateDecision } from "./GateDecision.ts";

export interface Gate {
  check(capability: Capability, phase: Phase): GateDecision;
}