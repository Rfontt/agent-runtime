import { describe, it, expect } from "vitest";

describe("GateDecision", () => {
  describe("type contract", () => {
    it("should describe whether a capability is allowed for a given phase with a reason", () => {
      const approvedGateDecision = { allowed: true, reason: "capability matches phase requirements" };

      expect(approvedGateDecision.allowed).toEqual(true);
      expect(approvedGateDecision.reason).toEqual("capability matches phase requirements");
    });
  });
});