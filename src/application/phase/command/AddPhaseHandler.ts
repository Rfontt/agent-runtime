import type { WorkflowRepository } from "../../../domain/workflow/WorkflowRepository.ts";
import type { AddPhaseCommand } from "./AddPhaseCommand.ts";
import type { AddPhaseCommandResult } from "./AddPhaseCommandResult.ts";
import { Phase } from "../../../domain/phase/Phase.ts";
import { PhaseId } from "../../../domain/phase/PhaseId.ts";

export class AddPhaseHandler {
  readonly workflowRepository: WorkflowRepository;

  constructor(workflowRepository: WorkflowRepository) {
    this.workflowRepository = workflowRepository;
  }

  handle(command: AddPhaseCommand): AddPhaseCommandResult {
    const workflow = this.workflowRepository.findById(command.workflowId);

    if (workflow === null) {
      throw new Error("WORKFLOW_NOT_FOUND");
    }

    const phase = new Phase(new PhaseId(crypto.randomUUID()), command.phaseType, "IN_PROGRESS");
    const updatedWorkflow = workflow.addPhase(phase);

    this.workflowRepository.save(updatedWorkflow);

    return {
      workflowId: updatedWorkflow.id,
      phaseId: phase.id,
      phaseType: phase.type,
      state: phase.state,
    };
  }
}