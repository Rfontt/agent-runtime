import { describe, it, expect } from "vitest";
import fc from "fast-check";
import { DecisionResponse } from "../../../src/domain/policy/DecisionResponse.ts";
import {
  anAllowResponse,
  aDenyResponse,
} from "./DecisionResponseTestFixture.ts";

describe("DecisionResponse", () => {
  describe("construction", () => {
    it("should build an ALLOW response with the expected reason", () => {
      const result = new DecisionResponse("ALLOW", "allowed by default");
      const expected = anAllowResponse();

      expect(result).toEqual(expected);
    });

    it("should build a DENY response with the expected reason", () => {
      const result = new DecisionResponse("DENY", "rule matched");
      const expected = aDenyResponse();

      expect(result).toEqual(expected);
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