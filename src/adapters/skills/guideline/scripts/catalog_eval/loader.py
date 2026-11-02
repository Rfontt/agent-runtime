"""Load eval modules and evaluate their exported RULES."""

from __future__ import annotations

import importlib.util
import re
import sys
import types
from pathlib import Path

from ..contract import annotate
from . import harness, support


def _load(path: Path, catalog_root: Path):
    relative = path.relative_to(catalog_root).with_suffix("")
    parts = ["guideline_catalog_eval", *(re.sub(r"[^A-Za-z0-9_]", "_", item) for item in relative.parts)]
    module_name = ".".join(parts)
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load catalog eval module {path}")
    module = importlib.util.module_from_spec(spec)
    before_modules = set(sys.modules)
    before_path = list(sys.path)
    sys.modules["harness"] = harness
    sys.modules["support"] = support
    for index in range(1, len(parts)):
        package_name = ".".join(parts[:index])
        package_path = catalog_root.joinpath(*relative.parts[: index - 1])
        package = types.ModuleType(package_name)
        package.__path__ = [str(package_path)]
        sys.modules[package_name] = package
    sys.path.insert(0, str(path.parent))
    sys.path.insert(0, str(catalog_root))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = before_path
        for name in set(sys.modules) - before_modules:
            if name not in {"harness", "support"}:
                sys.modules.pop(name, None)
    return module


def _check(spec) -> dict:
    if len(spec) == 4:
        rule_id, source, expectation, evaluate = spec
        entry = harness.check(rule_id, expectation, evaluate)
        entry["source"] = source
        return entry
    rule_id, expectation, evaluate = spec
    return harness.check(rule_id, expectation, evaluate)


def _module_path(path: Path, catalog_root: Path) -> str:
    try:
        return path.relative_to(support.TARGET).as_posix()
    except ValueError:
        return path.relative_to(catalog_root).as_posix()


def collect(
    catalog_root: Path,
    families: list[tuple[str | None, Path]],
    layers: tuple[str, ...] = (),
) -> list[dict]:
    results = []
    for layer, path in families:
        module = _load(path, catalog_root)
        checked = [_check(spec) for spec in module.RULES]
        annotated = annotate(checked, "eval", layer or (layers[0] if len(layers) == 1 else None))
        module_path = _module_path(path, catalog_root)
        for entry in annotated:
            entry["module"] = module_path
        results.extend(annotated)
    return results
