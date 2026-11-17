"""Read and validate a tripwire snapshot file."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, Optional

import tripwire_model


def read(path: str) -> Optional[Dict[str, object]]:
    """Return a normalized snapshot, or None after reporting the violation."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print("snapshot: cannot read {path}: {error}".format(path=path, error=error), file=sys.stderr)
        return None
    if not _valid(data):
        print("snapshot: invalid: " + path, file=sys.stderr)
        return None
    return tripwire_model.capture(data["head"], data["status"])


def _valid(data: object) -> bool:
    if not isinstance(data, dict):
        return False
    if not isinstance(data.get("head"), str) or not isinstance(data.get("status"), list):
        return False
    return all(isinstance(line, str) for line in data["status"])
