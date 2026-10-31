import type { PhaseRepository } from "../../../domain/phase/PhaseRepository.ts";
import type { SetPhaseResultCommand } from "./SetPhaseResultCommand.ts";
import type { SetPhaseResultCommandResult } from "./SetPhaseResultCommandResult.ts";

export class SetPhaseResultHandler {
  readonly phaseRepository: PhaseRepository;

  constructor(phaseRepository: PhaseRepository) {
    this.phaseRepository = phaseRepository;
  }

  handle(command: SetPhaseResultCommand): SetPhaseResultCommandResult {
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
