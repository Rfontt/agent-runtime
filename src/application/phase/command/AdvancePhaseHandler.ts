import type { WorkflowRepository } from "../../../domain/workflow/WorkflowRepository.ts";
import type { AdvancePhaseCommand } from "./AdvancePhaseCommand.ts";
import type { AdvancePhaseCommandResult } from "./AdvancePhaseCommandResult.ts";
import { Phase } from "../../../domain/phase/Phase.ts";
import { PhaseId } from "../../../domain/phase/PhaseId.ts";
import { nextPhaseType } from "../../../domain/phase/PhaseFlow.ts";

export class AdvancePhaseHandler {
  readonly workflowRepository: WorkflowRepository;

  constructor(workflowRepository: WorkflowRepository) {
    this.workflowRepository = workflowRepository;
  }

  handle(command: AdvancePhaseCommand): AdvancePhaseCommandResult {
    const workflow = this.workflowRepository.findById(command.workflowId);

    if (workflow === null) {
      throw new Error("WORKFLOW_NOT_FOUND");
    }

    const lastPhase = workflow.phases[workflow.phases.length - 1];

    if (lastPhase === undefined) {
      throw new Error("NO_PHASE_TO_ADVANCE");
    }

    if (lastPhase.state !== "APPROVED" && lastPhase.state !== "COMPLETED") {
      throw new Error("PHASE_NOT_CONCLUDED");
    }

    const nextType = nextPhaseType(lastPhase.type);

    if (nextType === null) {
      throw new Error("NO_NEXT_PHASE");
    }

    const phase = new Phase(new PhaseId(crypto.randomUUID()), nextType, "IN_PROGRESS");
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