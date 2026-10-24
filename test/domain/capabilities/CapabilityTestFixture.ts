import { CapabilityId } from "../../../src/domain/capabilities/CapabilityId.ts";
import { Capability } from "../../../src/domain/capabilities/Capability.ts";

const CAPABILITY_ID = "770e8400-e29b-41d4-a716-446655440001";

export const FILE_WRITE_CAPABILITY_ID = new CapabilityId("f6a7b8c9-d0e1-2345-fabc-456789012345");
export const SHELL_EXEC_CAPABILITY_ID = new CapabilityId("a7b8c9d0-e1f2-3456-abcd-567890123456");

export const aCapabilityId = (value = CAPABILITY_ID): CapabilityId =>
  new CapabilityId(value);

export const aCapability = (): Capability =>
  new Capability(aCapabilityId(), "file_write");

export const aCapabilityWithParams = ({
  id = aCapabilityId(),
  name = "file_write",
}: {
  id?: CapabilityId;
  name?: string;
} = {}): Capability => new Capability(id, name);