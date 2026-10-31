import type { AddPhaseHandler } from "../../../application/phase/command/AddPhaseHandler.ts";
import type { GetPhaseHandler } from "../../../application/phase/query/GetPhaseHandler.ts";
import type { ApprovePhaseHandler } from "../../../application/phase/command/ApprovePhaseHandler.ts";
import type { RejectPhaseHandler } from "../../../application/phase/command/RejectPhaseHandler.ts";
import type { SetPhaseResultHandler } from "../../../application/phase/command/SetPhaseResultHandler.ts";
import type { CreateWorkflowHandler } from "../../../application/workflow/command/CreateWorkflowHandler.ts";
import type { GetWorkflowHandler } from "../../../application/workflow/query/GetWorkflowHandler.ts";

export type ToolHandlers = {
  addPhase: Pick<AddPhaseHandler, "handle">;
  getPhase: Pick<GetPhaseHandler, "handle">;
  approvePhase: Pick<ApprovePhaseHandler, "handle">;
  rejectPhase: Pick<RejectPhaseHandler, "handle">;
  setPhaseResult: Pick<SetPhaseResultHandler, "handle">;
  createWorkflow: Pick<CreateWorkflowHandler, "handle">;
  getWorkflow: Pick<GetWorkflowHandler, "handle">;
};
