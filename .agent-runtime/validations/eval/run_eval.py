from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
VALIDATIONS_DIR = EVAL_DIR.parent
sys.path.insert(0, str(EVAL_DIR))
sys.path.insert(0, str(VALIDATIONS_DIR))

import harness  # noqa: E402


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(f"validation_eval_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load eval module {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    rules = []
    for layer in ("domain", "application", "adapters"):
        rules.extend(_load(EVAL_DIR / f"{layer}.py").RULES)
    harness.run(rules)


if __name__ == "__main__":
    main()
