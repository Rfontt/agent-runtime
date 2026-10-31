import type { WorkflowRepository } from "../../../domain/workflow/WorkflowRepository.ts";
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

    const lastPhase = workflow.phases[workflow.phases.length - 1];

    if (lastPhase === undefined || lastPhase.state !== "AWAITING_APPROVAL") {
      throw new Error("NO_PHASE_AWAITING_APPROVAL");
    }

    const updatedWorkflow = workflow.approveLastPhase();

    this.workflowRepository.save(updatedWorkflow);

    return {
      workflowId: updatedWorkflow.id,
      phaseId: lastPhase.id,
      previousState: lastPhase.state,
      newState: "APPROVED",
    };
  }
}