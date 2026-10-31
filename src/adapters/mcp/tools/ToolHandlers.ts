import type { AddPhaseHandler } from "../../../application/phase/command/AddPhaseHandler.ts";
import type { FindPhaseHandler } from "../../../application/phase/query/FindPhaseHandler.ts";
import type { ApprovePhaseHandler } from "../../../application/phase/command/ApprovePhaseHandler.ts";
import type { RejectPhaseHandler } from "../../../application/phase/command/RejectPhaseHandler.ts";
import type { SetPhaseResultHandler } from "../../../application/phase/command/SetPhaseResultHandler.ts";
import type { CreateWorkflowHandler } from "../../../application/workflow/command/CreateWorkflowHandler.ts";
import type { FindWorkflowHandler } from "../../../application/workflow/query/FindWorkflowHandler.ts";

export type ToolHandlers = {
  addPhase: Pick<AddPhaseHandler, "handle">;
  findPhase: Pick<FindPhaseHandler, "handle">;
  approvePhase: Pick<ApprovePhaseHandler, "handle">;
  rejectPhase: Pick<RejectPhaseHandler, "handle">;
  setPhaseResult: Pick<SetPhaseResultHandler, "handle">;
  createWorkflow: Pick<CreateWorkflowHandler, "handle">;
  findWorkflow: Pick<FindWorkflowHandler, "handle">;
};
