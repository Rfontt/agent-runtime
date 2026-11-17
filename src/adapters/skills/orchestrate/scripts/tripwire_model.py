"""Snapshot comparison and ignore rules for the read-only tripwire."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

DISPATCH_PREFIX = ".agent-runtime/dispatch"


def capture(
    head_commit: str,
    status_lines: List[str],
    expand: Optional[Callable[[str], List[str]]] = None,
) -> Dict[str, object]:
    """Build the snapshot payload from git state."""
    return {"head": head_commit, "status": clean_status(status_lines, expand)}


def clean_status(
    status_lines: List[str],
    expand: Optional[Callable[[str], List[str]]] = None,
) -> List[str]:
    """Drop untracked dispatch artifacts and sort the remaining paths."""
    kept: List[str] = []
    for line in status_lines:
        if _ignored(line):
            continue
        if expand is not None and line.startswith("?? ") and _path(line) in (".agent-runtime", ".agent-runtime/"):
            children = expand(_path(line))
            if children and all(_under_dispatch(child) for child in children):
                continue
        kept.append(line)
    return sorted(kept)


def differences(before: Dict[str, object], after: Dict[str, object]) -> List[str]:
    """Return HEAD or path names whose snapshot state changed."""
    moved: List[str] = []
    if before.get("head") != after.get("head"):
        moved.append("HEAD")
    old = _by_path(clean_status(_lines(before.get("status"))))
    new = _by_path(clean_status(_lines(after.get("status"))))
    for path in sorted(set(old) | set(new)):
        if old.get(path) != new.get(path):
            moved.append(path)
    return moved


def _ignored(line: str) -> bool:
    if not line.startswith("?? "):
        return False
    return _under_dispatch(_path(line))

def _under_dispatch(path: str) -> bool:
    return path == DISPATCH_PREFIX or path.startswith(DISPATCH_PREFIX + "/")


def _path(line: str) -> str:
    path = line[3:]
    if " -> " in path:
        path = path.split(" -> ", 1)[1]
    if len(path) >= 2 and path.startswith('"') and path.endswith('"'):
        path = path[1:-1]
    return path


def _by_path(status_lines: List[str]) -> Dict[str, str]:
    return {_path(line): line for line in status_lines}


def _lines(value: object) -> List[str]:
    if not isinstance(value, list):
        return []
    return [line for line in value if isinstance(line, str)]
