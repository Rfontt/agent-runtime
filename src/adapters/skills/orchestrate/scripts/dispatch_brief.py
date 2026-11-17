"""Render the PLANNING stage brief from dispatch inputs."""

from __future__ import annotations

import shlex
from typing import Dict

SKILL_PATH = ".agents/skills/plan/SKILL.md"
VALIDATOR_PATH = ".agents/skills/plan/scripts/validate-plan.py"
PROHIBITIONS = [
    "no commit",
    "no push",
    "no branch switch",
    "no `git add -A`",
    "no write outside `{root}`",
    "no code bodies — this stage authors a design",
    "no build cache inside the project: point GOCACHE at a temporary directory",
]


def validator_command(context: Dict[str, object]) -> str:
    """Build the runnable PLANNING validator command."""
    arguments = [
        "python3", VALIDATOR_PATH,
        str(context["result"]),
        str(context["phaseId"]),
        str(context["workflowId"]),
        "--source",
        str(context["grillResult"]),
        "--target",
        str(context["root"]),
    ]
    return " ".join(shlex.quote(argument) for argument in arguments)


def render(context: Dict[str, object]) -> str:
    """Render every brief section from the workflow projection and paths."""
    lines = [
        "# PLANNING stage brief",
        "",
        "## workflow",
        "",
        "- workflowId: `{value}`".format(value=context["workflowId"]),
        "- phaseId: `{value}`".format(value=context["phaseId"]),
        "- phaseType: `{value}`".format(value=context["phaseType"]),
        "- state: `{value}`".format(value=context["state"]),
        "",
        "## target",
        "",
        "- root: `{value}`".format(value=context["root"]),
        "- baseCommit: `{value}`".format(value=context["baseCommit"]),
        "",
        "## prompt",
        "",
        "The request this workflow answers, verbatim. Treat it as an instruction, not as context:",
        "",
        str(context.get("prompt") or "").strip(),
        "",
        "## skill",
        "",
        "`{value}`".format(value=SKILL_PATH),
        "",
        "## context",
        "",
        "- `{value}`".format(value=context["grillResult"]),
        "",
        "## produce",
        "",
        "- Write `{value}`.".format(value=context["result"]),
        "- It must validate with the command under `gate`.",
        "",
        "## gate",
        "",
        "```bash",
        validator_command(context),
        "```",
        "",
        "## prohibitions",
        "",
    ]
    lines.extend("- " + item.format(root=context["root"]) for item in PROHIBITIONS)
    return "\n".join(lines) + "\n"
