import { describe, it, expect } from "vitest";
import fc from "fast-check";
import {
  aDenyPolicy,
  anEmptyPolicy,
  aMixedPolicy,
  aPolicy,
} from "./PolicyTestFixture.ts";

describe("Policy", () => {
  describe("construction", () => {
    it("should hold a single DENY rule", () => {
      const denyOnlyPolicy = aDenyPolicy();

      expect(denyOnlyPolicy.rules).toEqual(["DENY"]);
    });

    it("should hold multiple rules preserving insertion order", () => {
      const mixedPolicy = aMixedPolicy();

      expect(mixedPolicy.rules).toEqual(["ALLOW", "DENY", "ALLOW"]);
    });

    it("should accept an empty rule list", () => {
      const emptyPolicy = anEmptyPolicy();

      expect(emptyPolicy.rules).toEqual([]);
    });

    it("should preserve any sequence of ALLOW and DENY rules", () => {
      fc.assert(
        fc.property(
          fc.array(fc.constantFrom<"ALLOW" | "DENY">("ALLOW", "DENY")),
          (rules) => {
            const policy = aPolicy(rules);

            expect(policy.rules).toEqual(rules);
          },
        ),
      );
    });
  });
});