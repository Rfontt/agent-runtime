const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export class CapabilityId {
  readonly value: string;

  constructor(value: string) {
    if (!UUID_PATTERN.test(value)) {
      throw new Error(`CapabilityId must be a valid UUID, got: ${value}`);
    }
    this.value = value;
  }

  equals(other: CapabilityId): boolean {
    return this.value === other.value;
  }
}