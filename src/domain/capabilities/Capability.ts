import { CapabilityId } from "./CapabilityId.ts";

export class Capability {
  readonly id: CapabilityId;
  readonly name: string;

  constructor(id: CapabilityId, name: string) {
    this.id = id;
    this.name = name;
  }
}