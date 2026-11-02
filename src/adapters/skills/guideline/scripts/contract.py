"""Shared result contract and rendering."""

from __future__ import annotations

import json
from typing import Iterable, Mapping, Sequence


def result(
    rule_id: str,
    status: str,
    message: str,
    evidence: str,
    *,
    severity: str = "error",
    **extra: object,
) -> dict:
    entry = {
        "id": rule_id,
        "status": status,
        "severity": severity,
        "message": message,
        "evidence": evidence,
    }
    entry.update(extra)
    return entry


def failure(rule_id: str, message: str, evidence: str, **extra: object) -> dict:
    return result(rule_id, "fail", message, evidence, **extra)


def annotate(
    entries: Iterable[Mapping[str, object]], concern: str, layer: str | None = None
) -> list[dict]:
    annotated = []
    for entry in entries:
        item = dict(entry)
        item.setdefault("severity", "error")
        item["concern"] = concern
        if layer is not None:
            item["layer"] = layer
        annotated.append(item)
    return annotated


def summarize(entries: Sequence[Mapping[str, object]]) -> dict:
    failures = sum(1 for entry in entries if entry.get("status") == "fail")
    return {
        "results": list(entries),
        "passed": len(entries) - failures,
        "failed": failures,
        "total": len(entries),
    }


def render_text(payload: Mapping[str, object]) -> str:
    lines = []
    for entry in payload.get("results", []):
        if not isinstance(entry, Mapping):
            continue
        lines.append(
            "{id}: {status} ({evidence})".format(
                id=entry.get("id", ""),
                status=entry.get("status", ""),
                evidence=entry.get("evidence", ""),
            )
        )
        issues = entry.get("issues", [])
        if isinstance(issues, list):
            for issue in issues[:20]:
                if isinstance(issue, Mapping):
                    lines.append(
                        "  {path}:{line}: {linter}: {text}".format(
                            path=issue.get("path", ""),
                            line=issue.get("line", 0),
                            linter=issue.get("linter", ""),
                            text=issue.get("text", ""),
                        )
                    )
    lines.append(
        "{passed} passed, {failed} failed of {total}".format(
            passed=payload.get("passed", 0),
            failed=payload.get("failed", 0),
            total=payload.get("total", 0),
        )
    )
    return "\n".join(lines)


def emit(payload: Mapping[str, object], as_json: bool = True) -> None:
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(render_text(payload))
