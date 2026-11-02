#!/usr/bin/env python3
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
GO_ROOT = next(parent for parent in HERE.parents if parent.name == "go")
sys.path.insert(0, str(GO_ROOT))

from checks.runner import layer_main


KIND_CHECKS = (
    GO_ROOT / "adapters/http/http-endpoint/checks/checks.py",
    GO_ROOT / "adapters/http/http-endpoint-test/checks/checks.py",
)


if __name__ == "__main__":
    layer_main(KIND_CHECKS)

