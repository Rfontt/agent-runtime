import readline from "node:readline";

type JsonRpcRequest = {
  jsonrpc: "2.0";
  id?: number | string;
  method: string;
  params?: Record<string, unknown>;
};

export type { JsonRpcRequest };

export type ToolCallHandler = (
  name: string,
  args: Record<string, unknown>,
) => { text: string; isError: boolean };

const PROTOCOL_VERSION = "2025-06-18";

export const buildMessageHandler = (
  tools: Array<{
    name: string;
    description: string;
    inputSchema: unknown;
  }>,
  callTool: ToolCallHandler,
) =>
  async (message: JsonRpcRequest): Promise<unknown | null> => {
    if (message.id === undefined) {
      return null;
    }
    switch (message.method) {
      case "initialize":
        return {
          jsonrpc: "2.0",
          id: message.id,
          result: {
            protocolVersion:
              message.params?.protocolVersion ?? PROTOCOL_VERSION,
            capabilities: { tools: {} },
            serverInfo: { name: "agent-runtime", version: "2.0.0" },
          },
        };
      case "ping":
        return { jsonrpc: "2.0", id: message.id, result: {} };
      case "tools/list":
        return { jsonrpc: "2.0", id: message.id, result: { tools } };
      case "tools/call": {
        const params = message.params as {
          name: string;
          arguments?: Record<string, unknown>;
        };
        const { text, isError } = callTool(
          params.name,
          params.arguments ?? {},
        );
        return {
          jsonrpc: "2.0",
          id: message.id,
          result: { content: [{ type: "text", text }], isError },
        };
      }
      case "resources/list":
        return { jsonrpc: "2.0", id: message.id, result: { resources: [] } };
      case "prompts/list":
        return { jsonrpc: "2.0", id: message.id, result: { prompts: [] } };
      default:
        return {
          jsonrpc: "2.0",
          id: message.id,
          error: { code: -32601, message: "Method not found" },
        };
    }
  };

export const run = (
  handleMessage: (message: JsonRpcRequest) => Promise<unknown | null>,
): void => {
  const rl = readline.createInterface({
    input: process.stdin,
    terminal: false,
  });
  const send = (obj: unknown) =>
    process.stdout.write(JSON.stringify(obj) + "\n");
  rl.on("line", (line) => {
    let message: JsonRpcRequest;
    try {
      message = JSON.parse(line);
    } catch {
      return;
    }
    handleMessage(message)
      .then((response) => {
        if (response !== null) {
          send(response);
        }
      })
      .catch((error) => {
        send({
          jsonrpc: "2.0",
          id: message.id,
          error: { code: -32603, message: String(error) },
        });
      });
  });
};