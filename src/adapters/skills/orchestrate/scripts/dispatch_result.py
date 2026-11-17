"""Read the PLANNING result produced by the harness."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from dispatch_error import DispatchError


def load(context: Dict[str, object]) -> Dict[str, object]:
    """Read and type-check the produced PLANNING result."""
    path = Path(str(context["result"]))
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise DispatchError(2, "result: cannot read {path}: {error}".format(path=path, error=error))
    if not isinstance(result, dict):
        raise DispatchError(2, "result: not an object: " + str(path))
    return result
