import type { PolicyRule } from "./PolicyRule.ts";

export class Policy {
  readonly rules: PolicyRule[];

  constructor(rules: PolicyRule[]) {
    this.rules = rules;
  }
}