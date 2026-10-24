import type { WorkflowRepository } from "../../domain/workflow/WorkflowRepository.ts";
import type { ApprovePhaseCommand } from "./ApprovePhaseCommand.ts";
import type { ApprovePhaseResult } from "./ApprovePhaseResult.ts";

export class ApprovePhaseHandler {
  readonly workflowRepository: WorkflowRepository;

  constructor(workflowRepository: WorkflowRepository) {
    this.workflowRepository = workflowRepository;
  }

  handle(command: ApprovePhaseCommand): ApprovePhaseResult {
    const workflow = this.workflowRepository.findById(command.workflowId);

    if (workflow === null) {
      throw new Error("WORKFLOW_NOT_FOUND");
    }

    const currentPhase = workflow.phases.find(
      (phase) => phase.state === "IN_PROGRESS",
    );

    if (currentPhase === undefined) {
      throw new Error("NO_PHASE_IN_PROGRESS");
    }

    const approvedPhase = currentPhase.approve();
    const updatedWorkflow = workflow.replacePhase(currentPhase.id, approvedPhase);

    this.workflowRepository.save(updatedWorkflow);

    return {
      workflowId: updatedWorkflow.id,
      phaseId: approvedPhase.id,
      previousState: currentPhase.state,
      newState: approvedPhase.state,
    };
  }
}