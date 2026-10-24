export class WorkflowId {
  readonly value: string;

  constructor(value: string) {
    this.value = value;
  }

  equals(other: WorkflowId): boolean {
    return this.value === other.value;
  }
}