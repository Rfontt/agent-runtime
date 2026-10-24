import { describe, it, expect } from "vitest";
import fc from "fast-check";
import { CapabilityId } from "../../../src/domain/capabilities/CapabilityId.ts";
import { aCapabilityWithParams } from "./CapabilityTestFixture.ts";

describe("Capability", () => {
  const FILE_WRITE_CAPABILITY_ID = new CapabilityId("f6a7b8c9-d0e1-2345-fabc-456789012345");
  const SHELL_EXEC_CAPABILITY_ID = new CapabilityId("a7b8c9d0-e1f2-3456-abcd-567890123456");

  describe("construction", () => {
    it("should assign the given CapabilityId", () => {
      const capability = aCapabilityWithParams({ id: FILE_WRITE_CAPABILITY_ID });

      expect(capability.id).toBe(FILE_WRITE_CAPABILITY_ID);
    });

    it("should assign the given capability name", () => {
      const shellExecCapability = aCapabilityWithParams({ name: "shell_exec" });

      expect(shellExecCapability.name).toEqual("shell_exec");
    });
  });

  describe("CapabilityId equality", () => {
    it("should consider the same CapabilityId equal to itself", () => {
      fc.assert(
        fc.property(fc.uuid(), (value) => {
          const capabilityId = new CapabilityId(value);

          expect(capabilityId.equals(capabilityId)).toEqual(true);
        }),
      );
    });

    it("should be symmetric regardless of comparison order", () => {
      fc.assert(
        fc.property(fc.uuid(), fc.uuid(), (firstIdValue, secondIdValue) => {
          const firstCapabilityId = new CapabilityId(firstIdValue);
          const secondCapabilityId = new CapabilityId(secondIdValue);

          expect(firstCapabilityId.equals(secondCapabilityId)).toEqual(
            secondCapabilityId.equals(firstCapabilityId),
          );
        }),
      );
    });

    it("should consider two CapabilityIds with the same value as equal", () => {
      const sameFileWriteCapabilityId = new CapabilityId(FILE_WRITE_CAPABILITY_ID.value);

      expect(FILE_WRITE_CAPABILITY_ID.equals(sameFileWriteCapabilityId)).toEqual(true);
    });

    it("should consider two CapabilityIds with different values as not equal", () => {
      expect(FILE_WRITE_CAPABILITY_ID.equals(SHELL_EXEC_CAPABILITY_ID)).toEqual(false);
    });
  });
});