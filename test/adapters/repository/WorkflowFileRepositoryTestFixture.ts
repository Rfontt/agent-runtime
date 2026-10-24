import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";

const WORKFLOW_ID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";
const PHASE_ID = "b2c3d4e5-f6a7-4901-bcde-f12345678901";

export const aTempBasePath = (): string =>
  mkdtempSync(join(tmpdir(), "agent-runtime-test-"));

export const cleanupTempPath = (path: string): void => {
  rmSync(path, { recursive: true, force: true });
};

export const aSavedWorkflow = (): Workflow => {
  const workflow = new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [],
    "IN_PROGRESS",
  );
  const phase = new Phase(new PhaseId(PHASE_ID), "GRILLING", "IN_PROGRESS");
  return workflow.addPhase(phase);
};

export const anUnknownWorkflowId = (): WorkflowId =>
  new WorkflowId("f9e8d7c6-b5a4-3210-fedc-ba9876543210");