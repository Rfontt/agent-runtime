"""Minimal MCP stdio client used by the orchestrate scripts.

Spawns the Agent Runtime MCP entrypoint, performs the initialize handshake and calls
one tool, decoding the JSON payload the server returns as text content.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parents[5]
DEFAULT_ENTRYPOINT = REPO_ROOT / "src" / "infra" / "entrypoints" / "mcp.ts"
PROTOCOL_VERSION = "2025-06-18"
CLIENT_INFO = {"name": "orchestrate", "version": "0.1.0"}


class McpToolError(Exception):
    """Raised when the MCP server cannot be reached or the tool call fails."""


def entrypoint() -> Path:
    override = os.environ.get("AGENT_RUNTIME_MCP_ENTRYPOINT")
    return Path(override) if override else DEFAULT_ENTRYPOINT


def workspace() -> str:
    inherited = os.environ.get("AGENT_RUNTIME_WORKSPACE")
    resolved = inherited or os.getcwd()

    if inherited and os.path.realpath(resolved) != os.path.realpath(os.getcwd()):
        print(
            "warning: AGENT_RUNTIME_WORKSPACE points to {resolved}, not to the current directory {cwd}; "
            "the workflow is written outside the project being grilled".format(
                resolved=resolved, cwd=os.getcwd()
            ),
            file=sys.stderr,
        )

    return resolved


def call_tool(name: str, arguments: dict, timeout: float = 30.0) -> dict:
    path = entrypoint()
    if not path.exists():
        raise McpToolError("MCP entrypoint not found: " + str(path))

    requests = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": CLIENT_INFO,
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        },
    ]
    stdin = "\n".join(json.dumps(request) for request in requests) + "\n"

    environment = os.environ.copy()
    environment["AGENT_RUNTIME_WORKSPACE"] = workspace()

    process = subprocess.Popen(
        ["node", str(path)],
        cwd=str(REPO_ROOT),
        env=environment,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        stdout, stderr = process.communicate(input=stdin, timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        raise McpToolError(
            "timed out after {timeout}s calling {name}".format(timeout=timeout, name=name)
        )

    response = _response_for(stdout, 2)
    if response is None:
        raise McpToolError(
            "no response for {name} (exit {code}); stderr: {stderr}".format(
                name=name, code=process.returncode, stderr=stderr.strip() or "<empty>"
            )
        )
    if "error" in response:
        error = response["error"]
        raise McpToolError(
            "{name} failed: {code} {message}".format(
                name=name,
                code=error.get("code"),
                message=error.get("message"),
            )
        )

    result = response.get("result") or {}
    text = _text_content(result)
    if result.get("isError"):
        raise McpToolError(text or "{name} failed".format(name=name))

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        raise McpToolError(
            "{name} returned a non-JSON payload: {payload}".format(
                name=name, payload=text[:200]
            )
        )


def _response_for(stdout: str, request_id: int) -> Optional[dict]:
    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        if message.get("id") == request_id:
            return message
    return None


def _text_content(result: dict) -> str:
    content = result.get("content") or []
    if not content:
        return ""
    first = content[0] or {}
    return first.get("text", "")
