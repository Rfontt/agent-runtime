import { AddPhaseHandler } from "../../application/phase/AddPhaseHandler.ts";
import { ApprovePhaseHandler } from "../../application/phase/ApprovePhaseHandler.ts";
import { RejectPhaseHandler } from "../../application/phase/RejectPhaseHandler.ts";
import { SetPhaseResultHandler } from "../../application/phase/SetPhaseResultHandler.ts";
import { CreateWorkflowHandler } from "../../application/workflow/CreateWorkflowHandler.ts";
import { WorkflowFileRepository } from "../../adapters/repository/WorkflowFileRepository.ts";
import { PhaseFileRepository } from "../../adapters/repository/PhaseFileRepository.ts";
import { MCP_TOOLS } from "../../adapters/mcp/McpTools.ts";
import { createToolDispatch } from "../../adapters/mcp/tools/ToolDispatch.ts";
import { buildMessageHandler, run } from "../../adapters/mcp/mcp-server.ts";

const BASE_PATH = process.env.AGENT_RUNTIME_WORKSPACE ?? process.cwd();
const repository = new WorkflowFileRepository(BASE_PATH);
const phaseRepository = new PhaseFileRepository(BASE_PATH, [
  "GRILLING-PLANNING",
  "PLANNING-REVIEWING",
  "REVIEWING-IMPLEMENTING",
]);

const callTool = createToolDispatch({
  addPhase: new AddPhaseHandler(repository),
  approvePhase: new ApprovePhaseHandler(repository),
  rejectPhase: new RejectPhaseHandler(repository),
  setPhaseResult: new SetPhaseResultHandler(phaseRepository),
  createWorkflow: new CreateWorkflowHandler(repository),
});

run(buildMessageHandler(MCP_TOOLS, callTool));
