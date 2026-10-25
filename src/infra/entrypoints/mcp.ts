import { AddPhaseHandler } from "../../application/phase/AddPhaseHandler.ts";
import { SetPhaseResultHandler } from "../../application/phase/SetPhaseResultHandler.ts";
import { CreateWorkflowHandler } from "../../application/workflow/CreateWorkflowHandler.ts";
import { WorkflowFileRepository } from "../../adapters/repository/WorkflowFileRepository.ts";
import { PhaseFileRepository } from "../../adapters/repository/PhaseFileRepository.ts";
import {
  PHASE_CREATE_TOOL,
  createPhaseCall,
} from "../../adapters/mcp/tools/phase/create.ts";
import {
  PHASE_SET_RESULT_TOOL,
  setPhaseResultCall,
} from "../../adapters/mcp/tools/phase/set-result.ts";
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
const phaseRepository = new PhaseFileRepository(BASE_PATH, [
  "GRILLING-PLANNING",
  "PLANNING-REVIEWING",
  "REVIEWING-IMPLEMENTING",
]);
const addPhaseHandler = new AddPhaseHandler(repository);
const setPhaseResultHandler = new SetPhaseResultHandler(phaseRepository);
const createWorkflowHandler = new CreateWorkflowHandler(repository);

const tools = [PHASE_CREATE_TOOL, PHASE_SET_RESULT_TOOL, WORKFLOW_CREATE_TOOL];

const toolMap: Record<
  string,
  (args: Record<string, unknown>) => { text: string; isError: boolean }
> = {
  "phase.create": (args) => createPhaseCall(addPhaseHandler, args),
  "phase.setResult": (args) => setPhaseResultCall(setPhaseResultHandler, args),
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