export class CapabilityId {
  readonly value: string;

  constructor(value: string) {
    this.value = value;
  }

  equals(other: CapabilityId): boolean {
    return this.value === other.value;
  }
}