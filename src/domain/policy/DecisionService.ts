import type { Policy } from "./Policy.ts";
import type { Capability } from "../capabilities/Capability.ts";
import type { DecisionResponse } from "./DecisionResponse.ts";
import type { Phase } from "../phase/Phase.ts";

export interface DecisionService {
  evaluate(
    policy: Policy,
    capability: Capability,
    phase: Phase,
  ): DecisionResponse;
}