import type { AddPhaseHandler } from "../../../application/phase/command/AddPhaseHandler.ts";
import type { FindPhaseQueryHandler } from "../../../application/phase/query/FindPhaseQueryHandler.ts";
import type { ApprovePhaseHandler } from "../../../application/phase/command/ApprovePhaseHandler.ts";
import type { RejectPhaseHandler } from "../../../application/phase/command/RejectPhaseHandler.ts";
import type { ReworkPhaseHandler } from "../../../application/phase/command/ReworkPhaseHandler.ts";
import type { SetPhaseResultHandler } from "../../../application/phase/command/SetPhaseResultHandler.ts";
import type { StartWorkflowHandler } from "../../../application/workflow/command/StartWorkflowHandler.ts";
import type { FindWorkflowQueryHandler } from "../../../application/workflow/query/FindWorkflowQueryHandler.ts";
import type { AdvancePhaseHandler } from "../../../application/phase/command/AdvancePhaseHandler.ts";

export type ToolHandlers = {
  addPhase: Pick<AddPhaseHandler, "handle">;
  findPhase: Pick<FindPhaseQueryHandler, "handle">;
  approvePhase: Pick<ApprovePhaseHandler, "handle">;
  rejectPhase: Pick<RejectPhaseHandler, "handle">;
  reworkPhase: Pick<ReworkPhaseHandler, "handle">;
  setPhaseResult: Pick<SetPhaseResultHandler, "handle">;
  startWorkflow: Pick<StartWorkflowHandler, "handle">;
  findWorkflow: Pick<FindWorkflowQueryHandler, "handle">;
  advancePhase: Pick<AdvancePhaseHandler, "handle">;
};
