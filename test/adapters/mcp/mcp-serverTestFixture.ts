import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { AddPhaseHandler } from "../../../src/application/phase/AddPhaseHandler.ts";
import { SetPhaseResultHandler } from "../../../src/application/phase/SetPhaseResultHandler.ts";
import { CreateWorkflowHandler } from "../../../src/application/workflow/CreateWorkflowHandler.ts";
import { WorkflowFileRepository } from "../../../src/adapters/repository/WorkflowFileRepository.ts";
import { PhaseFileRepository } from "../../../src/adapters/repository/PhaseFileRepository.ts";
import {
  PHASE_CREATE_TOOL,
  createPhaseCall,
} from "../../../src/adapters/mcp/tools/phase/create.ts";
import {
  PHASE_SET_RESULT_TOOL,
  setPhaseResultCall,
} from "../../../src/adapters/mcp/tools/phase/set-result.ts";
import {
  WORKFLOW_CREATE_TOOL,
  createWorkflowCall,
} from "../../../src/adapters/mcp/tools/workflow/create.ts";
import { buildMessageHandler } from "../../../src/adapters/mcp/mcp-server.ts";

export const aTempBasePath = (): string =>
  mkdtempSync(join(tmpdir(), "agent-runtime-test-"));

export const cleanupTempPath = (path: string): void => {
  rmSync(path, { recursive: true, force: true });
};

export const anInitializeResponse = ({
  id = 1,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: {
    protocolVersion: "2025-06-18",
    capabilities: { tools: {} },
    serverInfo: { name: "agent-runtime", version: "2.0.0" },
  },
});

export const aToolsListResponse = ({
  id = 2,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  result: { tools: [PHASE_CREATE_TOOL, PHASE_SET_RESULT_TOOL, WORKFLOW_CREATE_TOOL] },
});

export const aMethodNotFoundError = ({
  id = 7,
}: { id?: number } = {}): Record<string, unknown> => ({
  jsonrpc: "2.0",
  id,
  error: { code: -32601, message: "Method not found" },
});

export const makeHandleMessage = (basePath: string) => {
  const repository = new WorkflowFileRepository(basePath);
  const phaseRepository = new PhaseFileRepository(basePath, [
    "GRILLING-PLANNING",
    "PLANNING-REVIEWING",
    "REVIEWING-IMPLEMENTING",
  ]);
  const addPhaseHandler = new AddPhaseHandler(repository);
  const setPhaseResultHandler = new SetPhaseResultHandler(phaseRepository);
  const createWorkflowHandler = new CreateWorkflowHandler(repository);
  const toolMap: Record<
    string,
    (args: Record<string, unknown>) => { text: string; isError: boolean }
  > = {
    "phase.create": (args) => {
      try {
        return createPhaseCall(addPhaseHandler, args);
      } catch (error) {
        return {
          text: `ERROR: ${(error as Error).message}`,
          isError: true,
        };
      }
    },
    "phase.setResult": (args) => {
      try {
        return setPhaseResultCall(setPhaseResultHandler, args);
      } catch (error) {
        return {
          text: `ERROR: ${(error as Error).message}`,
          isError: true,
        };
      }
    },
    "workflow.create": (args) => {
      try {
        return createWorkflowCall(createWorkflowHandler, args);
      } catch (error) {
        return {
          text: `ERROR: ${(error as Error).message}`,
          isError: true,
        };
      }
    },
  };
  const unknownTool = (name: string) =>
    (_args: Record<string, unknown>) => ({
      text: `ERROR: unknown tool ${name}`,
      isError: true,
    });
  const callTool = (name: string, args: Record<string, unknown>) => {
    const tool = toolMap[name] || unknownTool(name);
    return tool(args);
  };
  return buildMessageHandler(
    [PHASE_CREATE_TOOL, PHASE_SET_RESULT_TOOL, WORKFLOW_CREATE_TOOL],
    callTool,
  );
};