import type { PhaseRepository } from "../../domain/phase/PhaseRepository.ts";
import type { PhaseResult } from "../../domain/phase/PhaseResult.ts";
import type { ChangePhaseRequest } from "../../domain/phase/ChangePhaseRequest.ts";
import type { SetPhaseResultRequest } from "../../domain/phase/SetPhaseResultRequest.ts";
import { Phase } from "../../domain/phase/Phase.ts";
import { WorkflowFileRepository } from "./WorkflowFileRepository.ts";
import { readWorkflow, replacePhase, requirePhaseIndex } from "./workflowFile.ts";

export class PhaseFileRepository implements PhaseRepository {
  readonly basePath: string;
  readonly phasesMatchFlag: string[];
  readonly workflowRepository: WorkflowFileRepository;

  constructor(basePath: string, phasesMatchFlag: string[]) {
    this.basePath = basePath;
    this.phasesMatchFlag = phasesMatchFlag;
    this.workflowRepository = new WorkflowFileRepository(basePath);
  }

  changePhase(request: ChangePhaseRequest): void {
    const transition = `${request.from}-${request.to}`;

    if (!this.phasesMatchFlag.includes(transition)) {
      throw new Error(`INVALID_PHASE_TRANSITION: ${transition}`);
    }

    const workflow = readWorkflow(this.basePath, request.workflowId);
    const phaseIndex = requirePhaseIndex(workflow, request.id);
    const updatedPhase = new Phase(request.id, request.to, "IN_PROGRESS");

    this.workflowRepository.save(replacePhase(workflow, phaseIndex, updatedPhase));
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
