import { DecisionResponse } from "../../../src/domain/policy/DecisionResponse.ts";

export const anAllowResponse = (): DecisionResponse =>
  new DecisionResponse("ALLOW", "allowed by default");

export const aDenyResponse = (): DecisionResponse =>
  new DecisionResponse("DENY", "rule matched");