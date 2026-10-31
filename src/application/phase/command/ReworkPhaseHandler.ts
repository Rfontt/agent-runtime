import type { WorkflowRepository } from "../../../domain/workflow/WorkflowRepository.ts";
import type { ReworkPhaseCommand } from "./ReworkPhaseCommand.ts";
import type { ReworkPhaseCommandResult } from "./ReworkPhaseCommandResult.ts";

export class ReworkPhaseHandler {
  readonly workflowRepository: WorkflowRepository;

  constructor(workflowRepository: WorkflowRepository) {
    this.workflowRepository = workflowRepository;
  }

  handle(command: ReworkPhaseCommand): ReworkPhaseCommandResult {
    const workflow = this.workflowRepository.findById(command.workflowId);

    if (workflow === null) {
      throw new Error("WORKFLOW_NOT_FOUND");
    }

    const lastPhase = workflow.phases[workflow.phases.length - 1];

    if (lastPhase === undefined || lastPhase.state !== "REPROVED") {
      throw new Error("NO_PHASE_REPROVED");
    }

    const updatedWorkflow = workflow.reworkLastPhase();

    this.workflowRepository.save(updatedWorkflow);

    return {
      workflowId: updatedWorkflow.id,
      phaseId: lastPhase.id,
      previousState: lastPhase.state,
      newState: "IN_PROGRESS",
      feedback: lastPhase.feedback,
    };
  }
}