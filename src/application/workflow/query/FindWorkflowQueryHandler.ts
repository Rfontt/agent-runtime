import type { WorkflowRepository } from "../../../domain/workflow/WorkflowRepository.ts";
import type { FindWorkflowQuery } from "./FindWorkflowQuery.ts";
import type { FindWorkflowQueryProjection } from "./FindWorkflowQueryProjection.ts";

export class FindWorkflowQueryHandler {
  readonly workflowRepository: WorkflowRepository;

  constructor(workflowRepository: WorkflowRepository) {
    this.workflowRepository = workflowRepository;
  }

  handle(query: FindWorkflowQuery): FindWorkflowQueryProjection {
    const workflow = this.workflowRepository.findById(query.workflowId);

    if (workflow === null) {
      throw new Error("WORKFLOW_NOT_FOUND");
    }

    return {
      workflowId: workflow.id,
      prompt: workflow.prompt,
      state: workflow.state,
      phases: workflow.phases.map((phase) => ({
        phaseId: phase.id,
        phaseType: phase.type,
        state: phase.state,
        result: phase.result,
        feedback: phase.feedback,
      })),
    };
  }
}
