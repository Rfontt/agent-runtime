"""Result-contract rules shared by the gate and its subcommands."""

from __future__ import annotations

from scripts.contract import annotate, summarize

from .harness import expect


def counts_are_derived() -> str | None:
    entries = [
        {"id": "A", "status": "pass"},
        {"id": "B", "status": "fail"},
        {"id": "C", "status": "pass"},
    ]
    payload = summarize(entries)
    return expect(
        payload == {"results": entries, "passed": 2, "failed": 1, "total": 3},
        repr(payload),
    )


def annotations_preserve_results() -> str | None:
    original = {"id": "A", "status": "pass", "evidence": "ok"}
    annotated = annotate([original], "validation", "domain")
    return expect(
        original == {"id": "A", "status": "pass", "evidence": "ok"}
        and annotated[0]["concern"] == "validation"
        and annotated[0]["layer"] == "domain"
        and annotated[0]["severity"] == "error",
        repr(annotated),
    )


RULES = (
    ("CONTRACT-01", "summary counts are derived from the results", counts_are_derived),
    ("CONTRACT-02", "annotation adds concern and layer without mutating results", annotations_preserve_results),
)
