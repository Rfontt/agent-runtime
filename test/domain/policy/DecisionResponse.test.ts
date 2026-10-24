import { describe, it, expect } from "vitest";
import fc from "fast-check";
import { DecisionResponse } from "../../../src/domain/policy/DecisionResponse.ts";
import {
  anAllowResponse,
  aDenyResponse,
  aDecisionResponse,
} from "./DecisionResponseTestFixture.ts";

describe("DecisionResponse", () => {
  describe("construction", () => {
    it("should build an ALLOW response with the expected reason", () => {
      const allowResponse = anAllowResponse();

      const expectedAllowResponse = aDecisionResponse({
        rule: "ALLOW",
        reason: "allowed by default",
      });

      expect(allowResponse).toEqual(expectedAllowResponse);
    });

    it("should build a DENY response with the expected reason", () => {
      const denyResponse = aDenyResponse();

      const expectedDenyResponse = aDecisionResponse({
        rule: "DENY",
        reason: "rule matched",
      });

      expect(denyResponse).toEqual(expectedDenyResponse);
    });

    it("should preserve any rule and reason combination", () => {
      fc.assert(
        fc.property(
          fc.constantFrom<"ALLOW" | "DENY">("ALLOW", "DENY"),
          fc.string(),
          (policyRule, decisionReason) => {
            const decisionResponse = new DecisionResponse(policyRule, decisionReason);

            expect(decisionResponse.rule).toEqual(policyRule);
            expect(decisionResponse.reason).toEqual(decisionReason);
          },
        ),
      );
    });
  });
});