import type { AddPhaseHandler } from "../../../application/phase/AddPhaseHandler.ts";
import type { GetPhaseHandler } from "../../../application/phase/GetPhaseHandler.ts";
import type { ApprovePhaseHandler } from "../../../application/phase/ApprovePhaseHandler.ts";
import type { RejectPhaseHandler } from "../../../application/phase/RejectPhaseHandler.ts";
import type { SetPhaseResultHandler } from "../../../application/phase/SetPhaseResultHandler.ts";
import type { CreateWorkflowHandler } from "../../../application/workflow/CreateWorkflowHandler.ts";
import type { GetWorkflowHandler } from "../../../application/workflow/GetWorkflowHandler.ts";

export type ToolHandlers = {
  addPhase: Pick<AddPhaseHandler, "handle">;
  getPhase: Pick<GetPhaseHandler, "handle">;
  approvePhase: Pick<ApprovePhaseHandler, "handle">;
  rejectPhase: Pick<RejectPhaseHandler, "handle">;
  setPhaseResult: Pick<SetPhaseResultHandler, "handle">;
  createWorkflow: Pick<CreateWorkflowHandler, "handle">;
  getWorkflow: Pick<GetWorkflowHandler, "handle">;
};
