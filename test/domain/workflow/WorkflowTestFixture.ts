import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";

const WORKFLOW_ID = "550e8400-e29b-41d4-a716-446655440001";
const PHASE_ID = "550e8400-e29b-41d4-a716-446655440002";
const PLANNING_PHASE_ID = "550e8400-e29b-41d4-a716-446655440003";
const REVIEWING_PHASE_ID = "550e8400-e29b-41d4-a716-446655440004";
const IMPLEMENTING_PHASE_ID = "550e8400-e29b-41d4-a716-446655440005";

export const GRILLING_WORKFLOW_ID = new WorkflowId("a1b2c3d4-e5f6-7890-abcd-ef1234567890");
export const PLANNING_WORKFLOW_ID = new WorkflowId("f9e8d7c6-b5a4-3210-fedc-ba9876543210");
export const FIRST_UUID = "11111111-1111-4111-1111-111111111111";
export const SECOND_UUID = "22222222-2222-4222-2222-222222222222";

export const aWorkflowId = (value = WORKFLOW_ID): WorkflowId =>
  new WorkflowId(value);

export const aWorkflowStarted = (): Workflow =>
  new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [],
    "IN_PROGRESS",
  );

export const aPhase = (): Phase =>
  new Phase(new PhaseId(PHASE_ID), "GRILLING", "AWAITING_APPROVAL");

export const anApprovedGrillingPhase = (): Phase =>
  new Phase(new PhaseId(PHASE_ID), "GRILLING", "APPROVED");

export const aPlanningPhase = (): Phase =>
  new Phase(new PhaseId(PLANNING_PHASE_ID), "PLANNING", "IN_PROGRESS");

export const aReviewingPhase = (): Phase =>
  new Phase(new PhaseId(REVIEWING_PHASE_ID), "REVIEWING", "IN_PROGRESS");

export const anImplementingPhase = (): Phase =>
  new Phase(new PhaseId(IMPLEMENTING_PHASE_ID), "IMPLEMENTING", "IN_PROGRESS");

export const aWorkflowWithPhase = (): Workflow =>
  new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [new Phase(new PhaseId(PHASE_ID), "GRILLING", "AWAITING_APPROVAL")],
    "IN_PROGRESS",
  );

export const aWorkflowWithApprovedGrilling = (): Workflow =>
  new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [new Phase(new PhaseId(PHASE_ID), "GRILLING", "APPROVED")],
    "IN_PROGRESS",
  );

export const aWorkflowWithApprovedImplementing = (): Workflow =>
  new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [new Phase(new PhaseId(IMPLEMENTING_PHASE_ID), "IMPLEMENTING", "APPROVED")],
    "IN_PROGRESS",
  );

export const aReprovedGrillingPhase = (): Phase =>
  new Phase(new PhaseId(PHASE_ID), "GRILLING", "REPROVED", { schemaVersion: 1 }, "missing 404");

export const aWorkflowWithReprovedPhase = (): Workflow =>
  new Workflow(
    new WorkflowId(WORKFLOW_ID),
    "test prompt",
    [new Phase(new PhaseId(PHASE_ID), "GRILLING", "REPROVED", { schemaVersion: 1 }, "missing 404")],
    "IN_PROGRESS",
  );
