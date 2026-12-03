#!/usr/bin/env python3
"""Review added TypeScript/Vitest test lines in a PR using a local Ollama GGUF model.

Enforces the strict tests-review invariant:
- Only added lines in test/**/*.ts are reviewed.
- Every finding's `line` MUST be an added line in the diff.
- Every finding's `evidence` MUST be a substring of that added line.
- Every `rule_id` MUST exist in the rules catalog.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

SYSTEM_PROMPT = (
    "You are a strict TypeScript/Vitest unit-test code reviewer. "
    "Review ONLY the added lines in the diff against the team's UT-TS rules "
    "(structure, fixtures, assertions, mocks, coverage). "
    "Return ONLY valid JSON with keys `findings` and `suppressed`. "
    "Each finding MUST have: `rule_id`, `file`, `line` (an exact added line number from the diff), "
    "`evidence` (an exact substring of that line), `severity` (`minor` or `major`), "
    "`message`, and `suggestion`. If there are no violations, return {\"findings\": [], \"suppressed\": []}."
)

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def parse_added_lines(base_ref: str, head_ref: str) -> dict[str, dict[int, str]]:
    """Extract {file_path: {new_line_number: line_text}} for added lines in test/**/*.ts."""
    cmd = [
        "git", "diff", "--unified=0", "--no-color",
        f"{base_ref}...{head_ref}", "--", "test/**/*.ts",
    ]
    diff = subprocess.check_output(cmd, text=True)

    files: dict[str, dict[int, str]] = {}
    current_file: str | None = None
    current_line = 0

    for raw in diff.splitlines():
        if raw.startswith("+++ b/"):
            current_file = raw[6:]
            files.setdefault(current_file, {})
            continue
        if raw.startswith("+++ /dev/null"):
            current_file = None
            continue
        m = HUNK_RE.match(raw)
        if m:
            current_line = int(m.group(1))
            continue
        if current_file is None:
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            files[current_file][current_line] = raw[1:]
            current_line += 1

    return {f: lines for f, lines in files.items() if lines}


def call_ollama(model: str, user_prompt: str, endpoint: str) -> dict[str, Any]:
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    req = urllib.request.Request(
        f"{endpoint.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    content = body["message"]["content"]
    return json.loads(content)


def validate_findings(
    raw_findings: list[dict[str, Any]],
    file_path: str,
    added_lines: dict[int, str],
    valid_rule_ids: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for f in raw_findings:
        rule_id = f.get("rule_id")
        line = f.get("line")
        evidence = f.get("evidence", "")
        if rule_id not in valid_rule_ids:
            rejected.append({"reason": f"unknown rule_id {rule_id}", "finding": f})
            continue
        if not isinstance(line, int) or line not in added_lines:
            rejected.append({"reason": f"line {line} is not an added line", "finding": f})
            continue
        if not evidence or evidence not in added_lines[line]:
            rejected.append({"reason": f"evidence not found on L{line}", "finding": f})
            continue
        accepted.append(
            {
                "rule_id": rule_id,
                "file": file_path,
                "line": line,
                "evidence": evidence,
                "severity": f.get("severity", "minor"),
                "message": f.get("message", ""),
                "suggestion": f.get("suggestion", ""),
            }
        )

    return accepted, rejected


def render_markdown(findings: list[dict[str, Any]], files_reviewed: int, model: str) -> str:
    header = f"## TS Unit Tests Review (`{model}`)\n\n"
    if not findings:
        return (
            header
            + f"Nenhuma violação encontrada nos **{files_reviewed}** arquivo(s) de teste alterados.\n"
        )

    majors = [f for f in findings if f["severity"] == "major"]
    minors = [f for f in findings if f["severity"] != "major"]
    lines = [
        header,
        f"Encontradas **{len(findings)}** violações em **{files_reviewed}** arquivo(s) "
        f"(`{len(majors)}` major, `{len(minors)}` minor).\n",
    ]

    for title, group in (("Major", majors), ("Minor", minors)):
        if not group:
            continue
        lines.append(f"### {title}\n")
        for f in group:
            lines.append(
                f"- **`{f['rule_id']}`** — `{f['file']}:{f['line']}`\n"
                f"  - **Evidência:** `{f['evidence']}`\n"
                f"  - **Problema:** {f['message']}\n"
                f"  - **Sugestão:** {f['suggestion']}"
            )
        lines.append("")

    return "\n".join(lines)


def build_pr_review_payload(
    findings: list[dict[str, Any]],
    files_reviewed: int,
    model: str,
    commit_id: str,
) -> dict[str, Any]:
    """Build GitHub Pull Request Review payload with inline line threads."""
    if not findings:
        return {
            "commit_id": commit_id,
            "event": "COMMENT",
            "body": (
                f"## TS Unit Tests Review (`{model}`)\n\n"
                f"Nenhuma violação encontrada nos **{files_reviewed}** arquivo(s) de teste alterados."
            ),
            "comments": [],
        }

    majors = sum(1 for f in findings if f["severity"] == "major")
    minors = len(findings) - majors
    comments = [
        {
            "path": f["file"],
            "line": f["line"],
            "side": "RIGHT",
            "body": (
                f"**[`{f['rule_id']}` · {f['severity']}]** {f['message']}\n\n"
                f"**Evidência:** `{f['evidence']}`\n"
                f"**Sugestão:** {f['suggestion']}"
            ),
        }
        for f in findings
    ]
    return {
        "commit_id": commit_id,
        "event": "COMMENT",
        "body": (
            f"## TS Unit Tests Review (`{model}`)\n\n"
            f"Encontradas **{len(findings)}** violações em **{files_reviewed}** arquivo(s) "
            f"(`{majors}` major, `{minors}` minor) — veja as threads inline abaixo."
        ),
        "comments": comments,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True, help="Base git ref/SHA (e.g. origin/main)")
    parser.add_argument("--head", default="HEAD", help="Head git ref/SHA")
    parser.add_argument("--model", required=True, help="Ollama model name (e.g. hf.co/user/repo:Q4_K_M)")
    parser.add_argument("--rules", type=Path, required=True, help="Path to ts-tests-rules.json")
    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument("--out-dir", type=Path, default=Path(".ts-tests-review"))
    args = parser.parse_args()

    rules_data = json.loads(args.rules.read_text(encoding="utf-8"))
    valid_rule_ids = {r["id"] for r in rules_data["rules"]}

    head_sha = subprocess.check_output(["git", "rev-parse", args.head], text=True).strip()
    added_by_file = parse_added_lines(args.base, head_sha)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    all_findings: list[dict[str, Any]] = []
    all_rejected: list[dict[str, Any]] = []

    for file_path, lines_map in added_by_file.items():
        prompt = f"File: {file_path}\nAdded lines:\n" + "\n".join(
            f"L{num}: {text}" for num, text in sorted(lines_map.items())
        )
        result = call_ollama(args.model, prompt, args.ollama_url)
        accepted, rejected = validate_findings(
            result.get("findings", []), file_path, lines_map, valid_rule_ids
        )
        all_findings.extend(accepted)
        all_rejected.extend(rejected)

    doc = {
        "schema_version": 1,
        "model": args.model,
        "files_reviewed": len(added_by_file),
        "findings": all_findings,
        "rejected_by_validator": all_rejected,
    }
    (args.out_dir / "findings.json").write_text(
        json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    report = render_markdown(all_findings, len(added_by_file), args.model)
    (args.out_dir / "report.md").write_text(report, encoding="utf-8")

    pr_review = build_pr_review_payload(all_findings, len(added_by_file), args.model, head_sha)
    (args.out_dir / "pr-review.json").write_text(
        json.dumps(pr_review, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(report)


if __name__ == "__main__":
    main()
