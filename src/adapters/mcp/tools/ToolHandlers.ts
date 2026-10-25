import type { AddPhaseHandler } from "../../../application/phase/AddPhaseHandler.ts";
import type { SetPhaseResultHandler } from "../../../application/phase/SetPhaseResultHandler.ts";
import type { CreateWorkflowHandler } from "../../../application/workflow/CreateWorkflowHandler.ts";

export type ToolHandlers = {
  addPhase: Pick<AddPhaseHandler, "handle">;
  setPhaseResult: Pick<SetPhaseResultHandler, "handle">;
  createWorkflow: Pick<CreateWorkflowHandler, "handle">;
};
