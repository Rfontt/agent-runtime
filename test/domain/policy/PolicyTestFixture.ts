import { Policy } from "../../../src/domain/policy/Policy.ts";
import type { PolicyRule } from "../../../src/domain/policy/PolicyRule.ts";

export const aPolicy = (rules: PolicyRule[] = ["ALLOW"]): Policy =>
  new Policy(rules);

export const anEmptyPolicy = (): Policy => new Policy([]);

export const aDenyPolicy = (): Policy => new Policy(["DENY"]);

export const aMixedPolicy = (): Policy =>
  new Policy(["ALLOW", "DENY", "ALLOW"]);