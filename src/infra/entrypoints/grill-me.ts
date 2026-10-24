import { CreateWorkflowHandler } from "../../application/workflow/CreateWorkflowHandler.ts";
import { WorkflowFileRepository } from "../../adapters/repository/WorkflowFileRepository.ts";

const prompt = process.argv[2];

if (prompt === undefined || prompt.length === 0) {
  console.error("Usage: npm run grill-me -- \"<prompt>\"");
  process.exit(1);
}

const BASE_PATH = process.env.AGENT_RUNTIME_WORKSPACE ?? process.cwd();
const repository = new WorkflowFileRepository(BASE_PATH);
const handler = new CreateWorkflowHandler(repository);

const result = handler.handle({ prompt });

console.log(
  JSON.stringify({
    workflowId: result.workflowId.value,
    phaseId: result.phaseId.value,
    phaseType: result.phaseType,
    state: result.state,
  }),
);