import type { WorkflowRepository } from "../../../domain/workflow/WorkflowRepository.ts";
import type { StartWorkflowCommand } from "./StartWorkflowCommand.ts";
import type { StartWorkflowCommandResult } from "./StartWorkflowCommandResult.ts";
import { Workflow } from "../../../domain/workflow/Workflow.ts";
import { Phase } from "../../../domain/phase/Phase.ts";
import { PhaseId } from "../../../domain/phase/PhaseId.ts";

export class StartWorkflowHandler {
  readonly workflowRepository: WorkflowRepository;

  constructor(workflowRepository: WorkflowRepository) {
    this.workflowRepository = workflowRepository;
  }

  handle(command: StartWorkflowCommand): StartWorkflowCommandResult {
    const workflow = Workflow.start(command.prompt);
    const phase = new Phase(new PhaseId(crypto.randomUUID()), "GRILLING", "IN_PROGRESS");
    const workflowWithPhase = workflow.addPhase(phase);

    this.workflowRepository.save(workflowWithPhase);

    return {
      workflowId: workflowWithPhase.id,
      phaseId: phase.id,
      phaseType: phase.type,
      state: phase.state,
    };
  }
}