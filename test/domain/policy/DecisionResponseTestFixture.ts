import { DecisionResponse } from "../../../src/domain/policy/DecisionResponse.ts";
import type { PolicyRule } from "../../../src/domain/policy/PolicyRule.ts";

export const anAllowResponse = (): DecisionResponse =>
  new DecisionResponse("ALLOW", "allowed by default");

export const aDenyResponse = (): DecisionResponse =>
  new DecisionResponse("DENY", "rule matched");

export const aDecisionResponse = ({
  rule = "ALLOW" as PolicyRule,
  reason = "default reason",
}: {
  rule?: PolicyRule;
  reason?: string;
} = {}): DecisionResponse => new DecisionResponse(rule, reason);