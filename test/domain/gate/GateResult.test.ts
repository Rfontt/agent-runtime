import { describe, it, expect } from "vitest";

describe("GateResult", () => {
  describe("type contract", () => {
    it("should describe the gate evaluation outcome with a reason", () => {
      const rejectedGateResult = { allowed: false, reason: "phase not yet approved" };

      expect(rejectedGateResult.allowed).toEqual(false);
      expect(rejectedGateResult.reason).toEqual("phase not yet approved");
    });
  });
});