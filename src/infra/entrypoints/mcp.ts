import { AddPhaseHandler } from "../../application/phase/AddPhaseHandler.ts";
import { CreateWorkflowHandler } from "../../application/workflow/CreateWorkflowHandler.ts";
import { WorkflowFileRepository } from "../../adapters/repository/WorkflowFileRepository.ts";
import {
  PHASE_CREATE_TOOL,
  createPhaseCall,
} from "../../adapters/mcp/tools/phase/create.ts";
import {
  WORKFLOW_CREATE_TOOL,
  createWorkflowCall,
} from "../../adapters/mcp/tools/workflow/create.ts";
import {
  buildMessageHandler,
  run,
} from "../../adapters/mcp/mcp-server.ts";

const BASE_PATH = process.env.AGENT_RUNTIME_WORKSPACE ?? process.cwd();
const repository = new WorkflowFileRepository(BASE_PATH);
const addPhaseHandler = new AddPhaseHandler(repository);
const createWorkflowHandler = new CreateWorkflowHandler(repository);

const tools = [PHASE_CREATE_TOOL, WORKFLOW_CREATE_TOOL];

const toolMap: Record<
  string,
  (args: Record<string, unknown>) => { text: string; isError: boolean }
> = {
  "phase.create": (args) => createPhaseCall(addPhaseHandler, args),
  "workflow.create": (args) => createWorkflowCall(createWorkflowHandler, args),
};

const callTool = (
  name: string,
  args: Record<string, unknown>,
): { text: string; isError: boolean } => {
  try {
    const tool = toolMap[name] || ((_args: Record<string, unknown>) => ({
      text: `ERROR: unknown tool ${name}`,
      isError: true,
    }));
    return tool(args);
  } catch (error) {
    return { text: `ERROR: ${(error as Error).message}`, isError: true };
  }
};

run(buildMessageHandler(tools, callTool));