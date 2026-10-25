import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { Phase } from "../../domain/phase/Phase.ts";
import type { PhaseId } from "../../domain/phase/PhaseId.ts";
import { Workflow } from "../../domain/workflow/Workflow.ts";
import type { WorkflowId } from "../../domain/workflow/WorkflowId.ts";
import { fromJSON } from "./serialization.ts";

export const WORKFLOWS_DIR = ".agent-runtime/workflows";

export const workflowFilePath = (
  basePath: string,
  workflowId: WorkflowId,
): string => join(basePath, WORKFLOWS_DIR, `${workflowId.value}.json`);

export const readWorkflow = (
  basePath: string,
  workflowId: WorkflowId,
): Workflow => fromJSON(JSON.parse(readFileSync(workflowFilePath(basePath, workflowId), "utf-8")));

export const requirePhaseIndex = (workflow: Workflow, phaseId: PhaseId): number => {
  const phaseIndex = workflow.phases.findIndex((phase) => phase.id.equals(phaseId));

  if (phaseIndex === -1) {
    throw new Error("PHASE_NOT_FOUND");
  }

  return phaseIndex;
};

export const replacePhase = (
  workflow: Workflow,
  phaseIndex: number,
  phase: Phase,
): Workflow =>
  new Workflow(
    workflow.id,
    workflow.prompt,
    workflow.phases.map((currentPhase, index) =>
      index === phaseIndex ? phase : currentPhase,
    ),
    workflow.state,
  );
