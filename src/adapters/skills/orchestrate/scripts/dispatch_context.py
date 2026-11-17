"""Prepare the PLANNING stage inputs and dispatch directory."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict
from uuid import UUID

import dispatch_brief
from dispatch_error import DispatchError
import git_state
import mcp_client


def prepare(projection: Dict[str, object], action: Dict[str, object], workflow_id: str) -> Dict[str, object]:
    """Create dispatch artifacts and return the paths the stage will use."""
    root = Path(mcp_client.workspace()).expanduser().resolve()
    try:
        git_state.ensure_repository(str(root))
        base_commit = git_state.head(str(root))
    except git_state.GitError:
        raise DispatchError(1, "target: not a git repository: " + str(root))

    phase_id = action.get("phaseId")
    if not isinstance(phase_id, str):
        raise DispatchError(2, "workflow: action has no phaseId")
    try:
        UUID(phase_id)
    except ValueError:
        raise DispatchError(2, "phaseId: not a uuid: " + phase_id)

    dispatch = root / ".agent-runtime" / "dispatch" / phase_id
    try:
        dispatch.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise DispatchError(1, "dispatch: cannot create {path}: {error}".format(path=dispatch, error=error))

    context: Dict[str, object] = {
        "workflowId": workflow_id,
        "phaseId": phase_id,
        "phaseType": "PLANNING",
        "state": action.get("state"),
        "root": str(root),
        "baseCommit": base_commit,
        "prompt": str(projection.get("prompt") or "").strip(),
        "grillResult": str(dispatch / "grill.result.json"),
        "brief": str(dispatch / "plan.brief.md"),
        "report": str(dispatch / "plan.report.md"),
        "result": str(dispatch / "plan.result.json"),
        "tripwire": str(dispatch / "tripwire.json"),
    }
    try:
        grill = _approved_grill(projection)
        Path(str(context["grillResult"])).write_text(json.dumps(grill, indent=2) + "\n", encoding="utf-8")
        Path(str(context["brief"])).write_text(dispatch_brief.render(context), encoding="utf-8")
    except OSError as error:
        raise DispatchError(1, "dispatch: cannot write artifacts: " + str(error))
    return context


def _approved_grill(projection: Dict[str, object]) -> Dict[str, object]:
    phases = projection.get("phases")
    if not isinstance(phases, list):
        raise DispatchError(3, "workflow: phases are missing")
    for phase in reversed(phases):
        if not isinstance(phase, dict):
            continue
        result = phase.get("result")
        if phase.get("phaseType") == "GRILLING" and phase.get("state") == "APPROVED" and isinstance(result, dict):
            return result
    raise DispatchError(3, "workflow: no approved GRILLING result")
