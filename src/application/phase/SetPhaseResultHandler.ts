import { WorkflowId } from "../../domain/workflow/WorkflowId.ts";
import { PhaseId } from "../../domain/phase/PhaseId.ts";
import type { PhaseRepository } from "../../domain/phase/PhaseRepository.ts";

export class SetPhaseResultHandler {
  readonly phaseRepository: PhaseRepository;

  constructor(phaseRepository: PhaseRepository) {
    this.phaseRepository = phaseRepository;
  }

  handle(command: SetPhaseResultCommand): SetPhaseResultResult {
    const result = this.phaseRepository.setResult(
      command.phaseId,
      command.workflowId,
      command.result,
    );

    return {
      phaseId: result.phaseId,
      workflowId: result.workflowId,
      state: result.state,
    };
  }
}

export type SetPhaseResultCommand = {
  phaseId: PhaseId;
  workflowId: WorkflowId;
  result: Record<string, unknown>;
};

export type SetPhaseResultResult = {
  phaseId: PhaseId;
  workflowId: WorkflowId;
  state: string;
};