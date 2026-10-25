import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { PhaseRepository, PhaseResult } from "../../domain/phase/PhaseRepository.ts";
import type { PhaseId } from "../../domain/phase/PhaseId.ts";
import type { WorkflowId } from "../../domain/workflow/WorkflowId.ts";
import type { PhaseType } from "../../domain/phase/PhaseType.ts";
import { Phase } from "../../domain/phase/Phase.ts";
import { Workflow } from "../../domain/workflow/Workflow.ts";
import { fromJSON } from "./serialization.ts";
import { WorkflowFileRepository } from "./WorkflowFileRepository.ts";

const WORKFLOWS_DIR = ".agent-runtime/workflows";

export class PhaseFileRepository implements PhaseRepository {
  readonly basePath: string;
  readonly phasesMatchFlag: string[];
  readonly workflowRepository: WorkflowFileRepository;

  constructor(basePath: string, phasesMatchFlag: string[]) {
    this.basePath = basePath;
    this.phasesMatchFlag = phasesMatchFlag;
    this.workflowRepository = new WorkflowFileRepository(basePath);
  }

  changePhase(
    id: PhaseId,
    workflowId: WorkflowId,
    from: PhaseType,
    to: PhaseType,
  ): void {
    const transition = `${from}-${to}`;

    if (!this.phasesMatchFlag.includes(transition)) {
      throw new Error(`INVALID_PHASE_TRANSITION: ${transition}`);
    }

    const filePath = join(this.basePath, WORKFLOWS_DIR, `${workflowId.value}.json`);
    const content = readFileSync(filePath, "utf-8");
    const json = JSON.parse(content);
    const workflow = fromJSON(json);

    const phaseIndex = workflow.phases.findIndex(
      (phase) => phase.id.equals(id),
    );

    if (phaseIndex === -1) {
      throw new Error("PHASE_NOT_FOUND");
    }

    const updatedPhases = workflow.phases.map((phase, index) =>
      index === phaseIndex
        ? new Phase(phase.id, to, "IN_PROGRESS")
        : phase,
    );

    const updatedWorkflow = new Workflow(
      workflow.id,
      workflow.prompt,
      updatedPhases,
      workflow.state,
    );

    this.workflowRepository.save(updatedWorkflow);
  }

  setResult(
    phaseId: PhaseId,
    workflowId: WorkflowId,
    result: Record<string, unknown>,
  ): PhaseResult {
    const filePath = join(this.basePath, WORKFLOWS_DIR, `${workflowId.value}.json`);
    const content = readFileSync(filePath, "utf-8");
    const json = JSON.parse(content);
    const workflow = fromJSON(json);

    const phaseIndex = workflow.phases.findIndex(
      (phase) => phase.id.equals(phaseId),
    );

    if (phaseIndex === -1) {
      throw new Error("PHASE_NOT_FOUND");
    }

    const phase = workflow.phases[phaseIndex];
    const updatedPhase = phase.withResult(result);

    const updatedPhases = workflow.phases.map((p, index) =>
      index === phaseIndex ? updatedPhase : p,
    );

    const updatedWorkflow = new Workflow(
      workflow.id,
      workflow.prompt,
      updatedPhases,
      workflow.state,
    );

    this.workflowRepository.save(updatedWorkflow);

    return {
      phaseId: updatedPhase.id,
      workflowId: workflow.id,
      state: updatedPhase.state,
    };
  }
}