"""Build the grill result contract from user answers and grill config."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "references" / "grill.json"

SCHEMA_URL = "https://raw.githubusercontent.com/Rfontt/agent-runtime/main/src/adapters/skills/grill-me/references/grill-result-v1.schema.json"


def build_team(config: dict) -> list[dict]:
    team = []
    for name, skill in config["layer_skills"].items():
        team.append({
            "agent": name,
            "layer": name,
            "skills": skill["skills"],
            "waits_for": skill["waits_for"],
        })
    return team


def build_error_catalog(answers: dict) -> list[dict]:
    raw = answers.get("endpoint_errors")
    if raw is None:
        return []
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return []
        return parsed if isinstance(parsed, list) else []
    return raw if isinstance(raw, list) else []


def build_grill_result(
    workflow_id: str,
    phase_id: str,
    answers: dict,
    config: dict,
) -> dict:
    questions = list(config["common_questions"])
    for trigger_config in config["branches"].values():
        questions.extend(trigger_config)

    answers_list = []
    seen_ids = set()
    for q in questions:
        qid = q["id"]
        answer = answers.get(qid)
        if answer is not None and qid not in seen_ids:
            seen_ids.add(qid)
            answers_list.append({
                "question_id": qid,
                "question": q["question"],
                "answer": answer,
            })

    team = build_team(config)
    error_catalog = build_error_catalog(answers)

    return {
        "schemaVersion": 1,
        "workflowId": workflow_id,
        "phaseId": phase_id,
        "answers": answers_list,
        "team": team,
        "errorCatalog": error_catalog,
        "isolation": config["isolation"].strip(),
        "createdAt": datetime.now(timezone.utc).isoformat(),
    }


def main():
    if len(sys.argv) < 4:
        print(
            "Usage: python grill-planner.py <workflowId> <phaseId> <answers.json>",
            file=sys.stderr,
        )
        sys.exit(1)

    workflow_id = sys.argv[1]
    phase_id = sys.argv[2]
    answers_path = sys.argv[3]

    config = json.loads(CONFIG_PATH.read_text())
    answers = json.loads(Path(answers_path).read_text())
    result = build_grill_result(workflow_id, phase_id, answers, config)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()