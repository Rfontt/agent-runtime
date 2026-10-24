import type { WorkflowId } from "./WorkflowId.ts";
import type { Workflow } from "./Workflow.ts";

export interface WorkflowRepository {
  save(workflow: Workflow): void;
  findById(id: WorkflowId): Workflow | null;
}