import type { PhaseRepository } from "../../domain/phase/PhaseRepository.ts";
import type { PhaseResult } from "../../domain/phase/PhaseResult.ts";
import type { SetPhaseResultRequest } from "../../domain/phase/SetPhaseResultRequest.ts";
import { WorkflowFileRepository } from "./WorkflowFileRepository.ts";
import { readWorkflow, replacePhase, requirePhaseIndex } from "./workflowFile.ts";

export class PhaseFileRepository implements PhaseRepository {
  readonly basePath: string;
  readonly workflowRepository: WorkflowFileRepository;

  constructor(basePath: string) {
    this.basePath = basePath;
    this.workflowRepository = new WorkflowFileRepository(basePath);
  }

  setResult(request: SetPhaseResultRequest): PhaseResult {
    const workflow = readWorkflow(this.basePath, request.workflowId);
    const phaseIndex = requirePhaseIndex(workflow, request.phaseId);
    const updatedPhase = workflow.phases[phaseIndex]
      .withResult(request.result)
      .submit();

    this.workflowRepository.save(replacePhase(workflow, phaseIndex, updatedPhase));

    return {
      phaseId: updatedPhase.id,
      workflowId: workflow.id,
      state: updatedPhase.state,
    };
  }
}
