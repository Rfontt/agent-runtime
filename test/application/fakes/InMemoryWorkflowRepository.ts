import type { WorkflowRepository } from "../../../src/domain/workflow/WorkflowRepository.ts";
import type { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import type { Workflow } from "../../../src/domain/workflow/Workflow.ts";

export class InMemoryWorkflowRepository implements WorkflowRepository {
  readonly workflows: Map<string, Workflow> = new Map();

  save(workflow: Workflow): void {
    this.workflows.set(workflow.id.value, workflow);
  }

  findById(id: WorkflowId): Workflow | null {
    return this.workflows.get(id.value) ?? null;
  }
}