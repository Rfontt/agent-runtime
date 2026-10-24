import type { PolicyRule } from "./PolicyRule.ts";

export class DecisionResponse {
  readonly rule: PolicyRule;
  readonly reason: string;

  constructor(rule: PolicyRule, reason: string) {
    this.rule = rule;
    this.reason = reason;
  }
}