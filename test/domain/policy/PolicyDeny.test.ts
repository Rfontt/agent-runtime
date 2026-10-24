import { describe, it, expect } from "vitest";
import fc from "fast-check";
import { PolicyDeny } from "../../../src/domain/policy/PolicyDeny.ts";
import { aPolicyDenyWithParams } from "./PolicyDenyTestFixture.ts";

describe("PolicyDeny", () => {
  describe("construction", () => {
    it("should hold the blocked file path", () => {
      const deniedFilePath = aPolicyDenyWithParams({ path: "/src/secret.ts" });

      expect(deniedFilePath.path).toEqual("/src/secret.ts");
    });

    it("should hold the reason for denial", () => {
      const deniedWithReason = aPolicyDenyWithParams({ reason: "blocked by security policy" });

      expect(deniedWithReason.reason).toEqual("blocked by security policy");
    });

    it("should preserve both path and reason for any input", () => {
      fc.assert(
        fc.property(fc.string(), fc.string(), (blockedPath, denialReason) => {
          const policyDeny = new PolicyDeny(blockedPath, denialReason);

          expect(policyDeny.path).toEqual(blockedPath);
          expect(policyDeny.reason).toEqual(denialReason);
        }),
      );
    });
  });
});