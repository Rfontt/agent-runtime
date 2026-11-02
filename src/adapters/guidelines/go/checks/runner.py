from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

from checks import support


def load_rules(checks_path: Path):
    spec = importlib.util.spec_from_file_location(f"guideline_checks_{abs(hash(checks_path))}", checks_path)
    if spec is None or spec.loader is None:
        raise ImportError("cannot load checks from " + str(checks_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rules = getattr(module, "RULES")
    for rule in rules:
        if len(rule) != 3:
            raise ValueError("a Check must be a three-tuple: " + repr(rule))
    return tuple(rules)


def _entry(rule_id: str, source: str, status: str, evidence: str) -> dict:
    return {
        "id": rule_id,
        "source": source,
        "status": status,
        "severity": "error",
        "message": f"{source} check",
        "evidence": evidence,
    }


def evaluate(rules, target: Path) -> List[dict]:
    entries: List[dict] = []
    for rule_id, source, callable_rule in rules:
        try:
            evaluations = callable_rule(target)
            if not isinstance(evaluations, (list, tuple)):
                evaluations = [evaluations]
        except Exception as error:
            entries.append(_entry(rule_id, source, "fail", f"{type(error).__name__}: {error}"))
            continue
        for evaluated in evaluations:
            evaluated_id, status, message = evaluated
            entries.append(_entry(evaluated_id, source, status, message))
    return entries


def _fixture_entries(rules, fixture_root: Path) -> List[dict]:
    entries: List[dict] = []
    for rule_id, source, callable_rule in rules:
        directory = fixture_root / source.lower()
        bad = directory / "bad"
        good = directory / "good"
        bad_entries = evaluate(((rule_id, source, callable_rule),), bad) if bad.is_dir() else []
        good_entries = evaluate(((rule_id, source, callable_rule),), good) if good.is_dir() else []
        bad_failed = bool(bad_entries) and all(item["status"] == "fail" for item in bad_entries)
        good_passed = bool(good_entries) and all(item["status"] == "pass" for item in good_entries)
        bad_evidence = bad_entries[0]["evidence"] if bad_entries else "fixture directory is missing"
        good_evidence = good_entries[0]["evidence"] if good_entries else "fixture directory is missing"
        entries.append(_entry(
            rule_id + ":bad",
            source,
            "pass" if bad_failed else "fail",
            ("bad fixture fails as required: " if bad_failed else "broken rule: bad fixture must fail; ") + bad_evidence,
        ))
        entries.append(_entry(
            rule_id + ":good",
            source,
            "pass" if good_passed else "fail",
            ("good fixture passes: " if good_passed else "good fixture must pass; ") + good_evidence,
        ))
    return entries


def report(entries: Sequence[dict]) -> dict:
    failures = [entry for entry in entries if entry["status"] == "fail"]
    return {
        "results": list(entries),
        "passed": len(entries) - len(failures),
        "failed": len(failures),
        "total": len(entries),
    }


def print_report(entries: Sequence[dict]) -> int:
    document = report(entries)
    print(json.dumps(document, indent=2))
    return 1 if document["failed"] else 0


def run_one(checks_path: Path, target: Path, fixtures: bool) -> int:
    rules = load_rules(checks_path)
    entries = _fixture_entries(rules, checks_path.parent / "fixtures") if fixtures else evaluate(rules, target)
    return print_report(entries)


def run_many(kind_checks: Iterable[Path], target: Path, fixtures: bool) -> int:
    entries: List[dict] = []
    for checks_path in kind_checks:
        rules = load_rules(checks_path)
        entries.extend(
            _fixture_entries(rules, checks_path.parent / "fixtures")
            if fixtures else evaluate(rules, target)
        )
    return print_report(entries)


def kind_main(checks_path: Path, argv: Optional[Sequence[str]] = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default=".")
    parser.add_argument("--fixtures", action="store_true")
    arguments = parser.parse_args(argv)
    target = Path(arguments.target).expanduser().resolve()
    if not arguments.fixtures and not target.is_dir():
        parser.error(f"target is not a directory: {target}")
    sys.exit(run_one(checks_path, target, arguments.fixtures))


def layer_main(kind_checks: Sequence[Path], argv: Optional[Sequence[str]] = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default=".")
    parser.add_argument("--fixtures", action="store_true")
    arguments = parser.parse_args(argv)
    target = Path(arguments.target).expanduser().resolve()
    if not arguments.fixtures and not target.is_dir():
        parser.error(f"target is not a directory: {target}")
    sys.exit(run_many(kind_checks, target, arguments.fixtures))

