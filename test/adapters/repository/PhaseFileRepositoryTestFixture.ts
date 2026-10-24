import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { WorkflowFileRepository } from "../../../src/adapters/repository/WorkflowFileRepository.ts";
import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";

const WORKFLOW_ID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";
const GRILLING_PHASE_ID = new PhaseId("b2c3d4e5-f6a7-4901-bcde-f12345678901");
const VALID_FLAGS = ["GRILLING-PLANNING", "PLANNING-IMPLEMENTING"];

export const aTempBasePath = (): string =>
  mkdtempSync(join(tmpdir(), "agent-runtime-test-"));

export const cleanupTempPath = (path: string): void => {
  rmSync(path, { recursive: true, force: true });
};

export const aSavedWorkflowWithGrillingPhase = (basePath: string): Workflow => {
  const workflow = new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [new Phase(GRILLING_PHASE_ID, "GRILLING", "IN_PROGRESS")],
    "IN_PROGRESS",
  );
  const repository = new WorkflowFileRepository(basePath);
  repository.save(workflow);
  return workflow;
};

export const anUpdatedWorkflowWithPlanningPhase = (): Workflow =>
  new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [new Phase(GRILLING_PHASE_ID, "PLANNING", "IN_PROGRESS")],
    "IN_PROGRESS",
  );

export const anExistingWorkflowId = (): WorkflowId =>
  new WorkflowId(WORKFLOW_ID);

export const aGrillingPhaseId = (): PhaseId => GRILLING_PHASE_ID;

export const validPhasesMatchFlag = (): string[] => VALID_FLAGS;