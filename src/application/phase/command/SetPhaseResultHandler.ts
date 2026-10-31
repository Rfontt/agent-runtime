import type { PhaseRepository } from "../../../domain/phase/PhaseRepository.ts";
import type { SetPhaseResultCommand } from "./SetPhaseResultCommand.ts";
import type { SetPhaseResultResult } from "./SetPhaseResultResult.ts";

export class SetPhaseResultHandler {
  readonly phaseRepository: PhaseRepository;

  constructor(phaseRepository: PhaseRepository) {
    this.phaseRepository = phaseRepository;
  }

  handle(command: SetPhaseResultCommand): SetPhaseResultResult {
    const result = this.phaseRepository.setResult({
      phaseId: command.phaseId,
      workflowId: command.workflowId,
      result: command.result,
    });

    return {
      phaseId: result.phaseId,
      workflowId: result.workflowId,
      state: result.state,
    };
  }
}
