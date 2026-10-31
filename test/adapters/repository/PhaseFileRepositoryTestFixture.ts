import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import type { PhaseResult } from "../../../src/domain/phase/PhaseResult.ts";
import type { SetPhaseResultRequest } from "../../../src/domain/phase/SetPhaseResultRequest.ts";

const WORKFLOW_ID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890";
const GRILLING_PHASE_ID = new PhaseId("b2c3d4e5-f6a7-4901-bcde-f12345678901");
const UNKNOWN_PHASE_ID = new PhaseId("d4e5f6a7-b8c9-0123-defa-234567890123");
const VALID_FLAGS = ["GRILLING-PLANNING", "PLANNING-IMPLEMENTING"];

export const aTempBasePath = (): string =>
  mkdtempSync(join(tmpdir(), "agent-runtime-test-"));

export const cleanupTempPath = (path: string): void => {
  rmSync(path, { recursive: true, force: true });
};

export const aWorkflowWithGrillingPhase = (): Workflow =>
  new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [new Phase(GRILLING_PHASE_ID, "GRILLING", "IN_PROGRESS")],
    "IN_PROGRESS",
  );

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

export const aGrillMeResult = (): Record<string, unknown> => ({
  schemaVersion: 1,
  answers: [
    {
      questionId: "is_new",
      question: "Is this a new workflow?",
      answer: "new",
    },
  ],
});

export const aSetResultRequest = (): SetPhaseResultRequest => ({
  phaseId: GRILLING_PHASE_ID,
  workflowId: new WorkflowId(WORKFLOW_ID),
  result: aGrillMeResult(),
});

export const anUnknownPhaseSetResultRequest = (): SetPhaseResultRequest => ({
  phaseId: UNKNOWN_PHASE_ID,
  workflowId: new WorkflowId(WORKFLOW_ID),
  result: aGrillMeResult(),
});

export const anUpdatedWorkflowWithResultPhase = (): Workflow =>
  new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [new Phase(GRILLING_PHASE_ID, "GRILLING", "AWAITING_APPROVAL", aGrillMeResult())],
    "IN_PROGRESS",
  );

export const aWorkflowWithApprovedGrillingPhase = (): Workflow =>
  new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [new Phase(GRILLING_PHASE_ID, "GRILLING", "APPROVED", aGrillMeResult())],
    "IN_PROGRESS",
  );

export const aPhaseResult = (): PhaseResult => ({
  phaseId: GRILLING_PHASE_ID,
  workflowId: new WorkflowId(WORKFLOW_ID),
  state: "AWAITING_APPROVAL",
});
