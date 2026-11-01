import type { WorkflowRepository } from "../../../domain/workflow/WorkflowRepository.ts";
import type { FindPhaseQuery } from "./FindPhaseQuery.ts";
import type { FindPhaseQueryProjection } from "./FindPhaseQueryProjection.ts";

export class FindPhaseQueryHandler {
  readonly workflowRepository: WorkflowRepository;

  constructor(workflowRepository: WorkflowRepository) {
    this.workflowRepository = workflowRepository;
  }

  handle(query: FindPhaseQuery): FindPhaseQueryProjection {
    const workflow = this.workflowRepository.findById(query.workflowId);

    if (workflow === null) {
      throw new Error("WORKFLOW_NOT_FOUND");
    }

    const phase = workflow.phases.find((candidate) => candidate.id.equals(query.phaseId));

    if (phase === undefined) {
      throw new Error("PHASE_NOT_FOUND");
    }

    return {
      workflowId: workflow.id,
      phase: {
        phaseId: phase.id,
        phaseType: phase.type,
        state: phase.state,
        result: phase.result,
        feedback: phase.feedback,
      },
    };
  }
}
