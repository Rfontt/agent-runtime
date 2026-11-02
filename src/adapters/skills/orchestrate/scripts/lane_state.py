"""Lane bookkeeping: what was opened, what was collected, what may open next.

The record lives beside the phase in `<root>/.agent-runtime/dispatch/<phaseId>/lanes.json`,
so a lane is opened once even if the orchestrator restarts between two lanes.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List


class LaneState:
    """Reads and writes the lane record of one IMPLEMENTING phase."""

    def __init__(self, root: str, phase_id: str) -> None:
        self.directory = Path(root) / ".agent-runtime" / "dispatch" / phase_id
        self.file = self.directory / "lanes.json"
        self.entries: Dict[str, Any] = {}
        if self.file.is_file():
            self.entries = json.loads(self.file.read_text(encoding="utf-8"))

    def ready(self, lanes: List[Dict[str, Any]], only: str = "") -> List[Dict[str, Any]]:
        openable = []
        for lane in lanes:
            if lane["name"] in self.entries:
                continue
            if only and lane["name"] != only:
                continue
            if all(self._status(dependency) == "collected" for dependency in lane["waitsFor"]):
                openable.append(lane)
        return openable

    def closed(self, lanes: List[Dict[str, Any]]) -> bool:
        return all(self._status(lane["name"]) == "collected" for lane in lanes)

    def base_exists(self, root: str, lane: Dict[str, Any]) -> bool:
        completed = subprocess.run(
            ["git", "-C", root, "rev-parse", "--verify", "--quiet", str(lane["base"])],
            capture_output=True, text=True,
        )
        return completed.returncode == 0

    def plan(self, lane: Dict[str, Any]) -> None:
        print("would open {0}: branch {1} from {2} at {3}".format(
            lane["name"], lane["branch"], lane["base"], lane["path"]
        ))

    def opened(self, lane: Dict[str, Any], pane: str) -> None:
        self.entries[str(lane["name"])] = {
            "branch": lane["branch"], "base": lane["base"], "path": lane["path"],
            "pane": pane, "status": "open",
        }
        self._save()

    def collected(self, name: str) -> None:
        if name in self.entries:
            self.entries[name]["status"] = "collected"
            self._save()

    def pane(self, name: str) -> str:
        return str((self.entries.get(name) or {}).get("pane") or "")

    def summary(self, lanes: List[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            "lanes": [
                {"name": lane["name"], "wave": lane["wave"], "status": self._status(lane["name"]),
                 "pane": self.pane(lane["name"])}
                for lane in lanes
            ]
        }

    def _status(self, name: str) -> str:
        return str((self.entries.get(name) or {}).get("status") or "pending")

    def _save(self) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(self.entries, indent=2) + "\n", encoding="utf-8")
