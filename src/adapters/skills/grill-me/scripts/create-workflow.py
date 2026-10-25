"""Create a workflow via the Agent Runtime MCP server."""

import json
import subprocess
import sys
from pathlib import Path

MCP_ENTRYPOINT = str(
    Path(__file__).resolve().parents[4] / "infra" / "entrypoints" / "mcp.ts"
)


def main():
    prompt = sys.argv[1] if len(sys.argv) > 1 else ""
    if not prompt:
        print("Usage: python create-workflow.py \"<prompt>\"", file=sys.stderr)
        sys.exit(1)

    request = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "workflow.create",
            "arguments": {"prompt": prompt},
        },
    })

    proc = subprocess.Popen(
        ["node", MCP_ENTRYPOINT],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    stdout, stderr = proc.communicate(input=request + "\n", timeout=10)

    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            message = json.loads(line)
            if message.get("id") == 1:
                text = message.get("result", {}).get("content", [{}])[0].get("text", "")
                if text.startswith("ERROR"):
                    print(text, file=sys.stderr)
                    sys.exit(1)
                data = json.loads(text)
                print(json.dumps(data))
                sys.exit(0)
        except (json.JSONDecodeError, KeyError, IndexError):
            continue

    if stderr:
        print(stderr, file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()