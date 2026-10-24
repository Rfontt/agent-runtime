export class PhaseId {
  readonly value: string;

  constructor(value: string) {
    this.value = value;
  }

  equals(other: PhaseId): boolean {
    return this.value === other.value;
  }
}