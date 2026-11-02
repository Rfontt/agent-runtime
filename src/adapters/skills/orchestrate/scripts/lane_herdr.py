"""The herdr surface a lane needs: worktree, pane and the command inside it."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List


class HerdrError(Exception):
    """Raised when herdr refuses a command or answers something unreadable."""


def worktree_command(root: str, lane: Dict[str, Any]) -> List[str]:
    return [
        "herdr", "worktree", "create",
        "--cwd", root,
        "--branch", str(lane["branch"]),
        "--base", str(lane["base"]),
        "--path", str(lane["path"]),
        "--label", str(lane["name"]),
        "--no-focus",
    ]


def create_worktree(root: str, lane: Dict[str, Any]) -> str:
    """Create the lane worktree and return the pane herdr opened with it."""
    completed = _run(worktree_command(root, lane))
    payload = _payload(completed, "worktree create")
    try:
        return str(payload["root_pane"]["pane_id"])
    except (KeyError, TypeError):
        raise HerdrError("herdr worktree create: no root_pane in the response")


def prompt(pane: str, text: str) -> None:
    _run(["herdr", "pane", "run", pane, text])


def agent_state(target: str) -> str:
    """Return the lane agent's herdr state: idle, working, blocked or unknown."""
    payload = _payload(_run(["herdr", "agent", "get", target]), "agent get")
    agent = payload.get("agent") or {}
    return str(agent.get("agent_status") or "unknown")


def send_keys(target: str, key: str) -> None:
    _run(["herdr", "agent", "send-keys", target, key])


def read_pane(pane: str, lines: int = 40) -> str:
    return _run(["herdr", "pane", "read", pane, "--source", "detection", "--lines", str(lines)])


def start_agent(pane: str, name: str, args: List[str]) -> None:
    _run(["herdr", "agent", "start", name, "--kind", "codex", "--pane", pane, "--"] + args)


def notification(title: str, body: str) -> None:
    try:
        _run(["herdr", "notification", "show", title, "--body", body, "--sound", "request"])
    except HerdrError:
        return


def _run(arguments: List[str]) -> str:
    try:
        completed = subprocess.run(arguments, capture_output=True, text=True)
    except OSError as error:
        raise HerdrError(str(error))
    if completed.returncode != 0:
        raise HerdrError(completed.stderr.strip() or completed.stdout.strip() or "herdr failed")
    return completed.stdout


def _payload(output: str, label: str) -> Dict[str, Any]:
    for line in output.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(message, dict) and isinstance(message.get("result"), dict):
            return message["result"]
    raise HerdrError(label + ": no JSON result")


def trust_codex(path: str) -> None:
    """Make the fresh worktree a directory codex will open without asking."""
    config = Path.home() / ".codex" / "config.toml"
    entry = '[projects."{path}"]\ntrust_level = "trusted"\n'.format(path=path)
    text = config.read_text(encoding="utf-8") if config.is_file() else ""
    if '[projects."' + path + '"]' in text:
        return
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(text + ("\n" if text and not text.endswith("\n") else "") + entry, encoding="utf-8")
