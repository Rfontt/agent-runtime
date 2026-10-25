import { spawn } from "node:child_process";
import { join } from "node:path";

const PROMPT = process.argv[2];
if (PROMPT === undefined || PROMPT.length === 0) {
  console.error("Usage: node create-workflow.ts \"<prompt>\"");
  process.exit(1);
}

const MCP_ENTRYPOINT = join(
  import.meta.dirname,
  "../../../../infra/entrypoints/mcp.ts",
);

const child = spawn("node", [MCP_ENTRYPOINT], {
  stdio: ["pipe", "pipe", "inherit"],
});

let buffer = "";

child.stdout.on("data", (chunk: Buffer) => {
  buffer += chunk.toString();
  const lines = buffer.split("\n");
  buffer = lines.pop() ?? "";

  for (const line of lines) {
    if (line.length === 0) continue;
    try {
      const message = JSON.parse(line);
      if (message.id === 1) {
        if (message.result.content[0].text.startsWith("ERROR")) {
          console.error(message.result.content[0].text);
          process.exit(1);
        }
        const data = JSON.parse(message.result.content[0].text);
        console.log(JSON.stringify(data));
        child.kill();
        process.exit(0);
      }
    } catch {
      // ignore parse errors for non-JSON lines
    }
  }
});

const request = JSON.stringify({
  jsonrpc: "2.0",
  id: 1,
  method: "tools/call",
  params: {
    name: "workflow.create",
    arguments: { prompt: PROMPT },
  },
});

child.stdin.write(request + "\n");
child.stdin.end();