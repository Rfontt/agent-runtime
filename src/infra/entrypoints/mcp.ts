import { AddPhaseHandler } from "../../application/phase/command/AddPhaseHandler.ts";
import { FindPhaseQueryHandler } from "../../application/phase/query/FindPhaseQueryHandler.ts";
import { ApprovePhaseHandler } from "../../application/phase/command/ApprovePhaseHandler.ts";
import { RejectPhaseHandler } from "../../application/phase/command/RejectPhaseHandler.ts";
import { ReworkPhaseHandler } from "../../application/phase/command/ReworkPhaseHandler.ts";
import { SetPhaseResultHandler } from "../../application/phase/command/SetPhaseResultHandler.ts";
import { StartWorkflowHandler } from "../../application/workflow/command/StartWorkflowHandler.ts";
import { FindWorkflowQueryHandler } from "../../application/workflow/query/FindWorkflowQueryHandler.ts";
import { AdvancePhaseHandler } from "../../application/phase/command/AdvancePhaseHandler.ts";
import { WorkflowFileRepository } from "../../adapters/repository/WorkflowFileRepository.ts";
import { PhaseFileRepository } from "../../adapters/repository/PhaseFileRepository.ts";
import { MCP_TOOLS } from "../../adapters/mcp/McpTools.ts";
import { createToolDispatch } from "../../adapters/mcp/tools/ToolDispatch.ts";
import { buildMessageHandler, run } from "../../adapters/mcp/mcp-server.ts";

const BASE_PATH = process.env.AGENT_RUNTIME_WORKSPACE ?? process.cwd();
const repository = new WorkflowFileRepository(BASE_PATH);
const phaseRepository = new PhaseFileRepository(BASE_PATH);

const callTool = createToolDispatch({
  addPhase: new AddPhaseHandler(repository),
  findPhase: new FindPhaseQueryHandler(repository),
  approvePhase: new ApprovePhaseHandler(repository),
  rejectPhase: new RejectPhaseHandler(repository),
  reworkPhase: new ReworkPhaseHandler(repository),
  setPhaseResult: new SetPhaseResultHandler(phaseRepository),
  startWorkflow: new StartWorkflowHandler(repository),
  findWorkflow: new FindWorkflowQueryHandler(repository),
  advancePhase: new AdvancePhaseHandler(repository),
});

run(buildMessageHandler(MCP_TOOLS, callTool));
