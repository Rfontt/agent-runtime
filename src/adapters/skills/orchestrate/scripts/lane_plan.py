"""Derive lanes, waves and branch bases from an approved plan result.

A lane is one `team[]` member: its branch, its worktree and its brief. The wave is one
plus the deepest of the lanes it waits for, so a lane never opens before its base
branch exists. Everything here is derived; nothing is authored.
"""

from __future__ import annotations

from typing import Any, Dict, List


class LanePlanError(Exception):
    """Raised when a plan cannot be turned into lanes."""


def build(plan: Dict[str, Any], slug: str, root: str, worktrees: str, base_branch: str) -> Dict[str, Any]:
    team = plan.get("team") or []
    tasks = plan.get("tasks") or []
    if not isinstance(team, list) or not team:
        raise LanePlanError("plan: team is empty")
    names = _names(team)
    lanes: List[Dict[str, object]] = []
    for member in team:
        name = member.get("agent")
        waits = member.get("waitsFor") or []
        for dependency in waits:
            if dependency not in names:
                raise LanePlanError("team[{0}].waitsFor: unknown lane {1}".format(name, dependency))
        orders = [task.get("order") for task in tasks if task.get("agent") == name]
        if not orders:
            raise LanePlanError("team[{0}]: no task in the plan".format(name))
        lanes.append({
            "name": name,
            "layer": member.get("layer"),
            "agent": name,
            "kinds": member.get("kinds") or [],
            "waitsFor": waits,
            "branch": "{0}/{1}".format(slug, name),
            "base": base_branch if not waits else None,
            "path": "{0}/{1}/{2}".format(worktrees.rstrip("/"), _directory(slug), name),
            "wave": 0,
            "tasks": sorted(orders),
            "brief": "{0}/{1}/{2}/TASK.md".format(worktrees.rstrip("/"), _directory(slug), name),
        })
    waves = _waves(lanes)
    for lane in lanes:
        lane["wave"] = waves[str(lane["name"])]
        if lane["base"] is None:
            lane["base"] = _base(lane, lanes)
            lane["basePath"] = _base_path(str(lane["base"]), lanes)
    ordered = sorted(lanes, key=lambda item: (item["wave"], item["name"]))
    return {
        "schemaVersion": 1,
        "workflowId": plan.get("workflowId"),
        "phaseId": plan.get("phaseId"),
        "sourcePhaseId": plan.get("sourcePhaseId"),
        "target": plan.get("target") or {"root": root, "baseCommit": ""},
        "waves": _grouped(ordered),
        "lanes": ordered,
        "mergeOrder": [lane["name"] for lane in ordered],
    }


def _names(team: List[dict]) -> List[str]:
    return [member.get("agent") for member in team]


def _waves(lanes: List[Dict[str, object]]) -> Dict[str, int]:
    by_name = {lane["name"]: lane for lane in lanes}
    resolved: Dict[str, int] = {}

    def depth(name: str, seen: List[str]) -> int:
        if name in resolved:
            return resolved[name]
        if name in seen:
            raise LanePlanError("team: dependency cycle through " + name)
        lane = by_name[name]
        waits = lane["waitsFor"]
        value = 1 if not waits else 1 + max(depth(dep, seen + [name]) for dep in waits)
        resolved[name] = value
        return value

    for lane in lanes:
        depth(lane["name"], [])
    return resolved


def _base(lane: Dict[str, object], lanes: List[Dict[str, object]]) -> str:
    by_name = {item["name"]: item for item in lanes}
    deepest = max(lane["waitsFor"], key=lambda dep: by_name[dep]["wave"])
    return str(by_name[deepest]["branch"])


def _base_path(branch: str, lanes: List[Dict[str, object]]) -> str:
    return str(next(item for item in lanes if item["branch"] == branch)["path"])


def _directory(slug: str) -> str:
    return slug.strip("/").replace("/", "-")


def _grouped(lanes: List[Dict[str, object]]) -> List[List[str]]:
    waves: List[List[str]] = []
    for lane in lanes:
        while len(waves) < lane["wave"]:
            waves.append([])
        waves[lane["wave"] - 1].append(lane["name"])
    return waves
