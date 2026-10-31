import { AddPhaseHandler } from "../../application/phase/command/AddPhaseHandler.ts";
import { GetPhaseHandler } from "../../application/phase/query/GetPhaseHandler.ts";
import { ApprovePhaseHandler } from "../../application/phase/command/ApprovePhaseHandler.ts";
import { RejectPhaseHandler } from "../../application/phase/command/RejectPhaseHandler.ts";
import { SetPhaseResultHandler } from "../../application/phase/command/SetPhaseResultHandler.ts";
import { CreateWorkflowHandler } from "../../application/workflow/command/CreateWorkflowHandler.ts";
import { GetWorkflowHandler } from "../../application/workflow/query/GetWorkflowHandler.ts";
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
  getPhase: new GetPhaseHandler(repository),
  approvePhase: new ApprovePhaseHandler(repository),
  rejectPhase: new RejectPhaseHandler(repository),
  setPhaseResult: new SetPhaseResultHandler(phaseRepository),
  createWorkflow: new CreateWorkflowHandler(repository),
  getWorkflow: new GetWorkflowHandler(repository),
});

run(buildMessageHandler(MCP_TOOLS, callTool));
