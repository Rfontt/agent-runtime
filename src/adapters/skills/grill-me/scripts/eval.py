"""Evaluate the grill-me contract and its deterministic rules.

Every rule exercises the shipped implementation (grill_rules, grill_result and the
grill-planner build), never a copy of it. Output follows the skill family format:
{"results": [...], "passed": n, "failed": n, "total": n}, exit 1 on failures.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Callable, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

from grill_result import load_schema, validate_result
from mcp_client import call_tool
from grill_rules import (
    FIXTURES_PATH,
    GrillRuleError,
    build_team,
    detect_triggers,
    gate,
    load_config,
    questions_for_triggers,
    result_is_readable,
    validate_answers,
    validate_cross_field,
)

WORKFLOW_ID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890"
PHASE_ID = "b2c3d4e5-f6a7-4901-bcde-f12345678901"


def read_fixture(name: str) -> dict:
    return json.loads((FIXTURES_PATH / name).read_text(encoding="utf-8"))


def check(rule_id: str, expectation: str, evaluate: Callable[[], Optional[str]]) -> dict:
    try:
        detail = evaluate()
    except Exception as error:  # noqa: BLE001 - a raised rule is a failed rule
        return result(rule_id, "fail", expectation, "{error}: {message}".format(
            error=type(error).__name__, message=error))
    if detail is None:
        return result(rule_id, "pass", expectation, "ok")
    return result(rule_id, "fail", expectation, detail)


def result(rule_id: str, status: str, message: str, evidence: str) -> dict:
    return {
        "id": rule_id,
        "status": status,
        "severity": "error",
        "message": message,
        "evidence": evidence,
    }


def expect(condition: bool, detail: str) -> Optional[str]:
    return None if condition else detail


def main() -> None:
    config = load_config()
    schema = load_schema()
    planner = load_module("grill-planner.py")

    results: List[dict] = []

    def valid_result() -> dict:
        return read_fixture("grill-result-v1-valid.json")

    def invalid_skill() -> dict:
        return read_fixture("grill-result-v1-invalid-skill.json")

    def answers_valid() -> dict:
        return read_fixture("answers-valid.json")

    def answers_endpoint_only() -> dict:
        return read_fixture("answers-endpoint-only.json")

    def answers_write_only() -> dict:
        return read_fixture("answers-write-only.json")

    results.append(check(
        "CONTRACT-01",
        "the valid fixture satisfies the result schema",
        lambda: expect(not validate_result(valid_result(), schema), "; ".join(validate_result(valid_result(), schema))),
    ))

    results.append(check(
        "CONTRACT-02",
        "a skill name outside the catalog is rejected",
        lambda: expect(
            any("skills" in error for error in validate_result(invalid_skill(), schema)),
            "invalid skill fixture was accepted by the schema",
        ),
    ))

    results.append(check(
        "CONTRACT-03",
        "the planner output for a valid answer set satisfies the schema",
        lambda: expect(
            not validate_result(
                planner.build_grill_result(
                    WORKFLOW_ID, PHASE_ID, answers_valid(), ["aggregate", "command", "endpoint"], config
                ),
                schema,
            ),
            "planner output does not satisfy the schema",
        ),
    ))

    results.append(check(
        "CONTRACT-04",
        "consumers read only AWAITING_APPROVAL with a non-null result",
        lambda: expect(
            result_is_readable("AWAITING_APPROVAL", valid_result())
            and not result_is_readable("IN_PROGRESS", read_fixture("grill-result-v1-wrong-state.json"))
            and not result_is_readable("AWAITING_APPROVAL", None),
            "the state gate accepted an unreadable phase",
        ),
    ))

    results.append(check(
        "ANSWER-01",
        "an answer outside the declared options is rejected",
        lambda: expect(
            any("command_side" in error for error in validate_answers(read_fixture("answers-invalid-option.json"), config)),
            "invalid option was accepted",
        ),
    ))

    results.append(check(
        "ANSWER-02",
        "an unknown question_id is rejected",
        lambda: expect(
            any("unknown question_id" in error for error in validate_answers({"mystery": "yes"}, config)),
            "unknown question_id was accepted",
        ),
    ))

    results.append(check(
        "ANSWER-03",
        "endpoint_errors must be a list of {error, status, message}",
        lambda: expect(
            any("endpoint errors" in error for error in validate_answers({"endpoint_errors": "404 not found"}, config)),
            "a free-text endpoint_errors answer was accepted",
        ),
    ))

    def team_endpoint_only() -> Optional[str]:
        team, _ = build_team(answers_endpoint_only(), ["endpoint"], config)
        agents = [entry["agent"] for entry in team]
        if agents != ["adapters"]:
            return "expected only the adapters agent, got " + ", ".join(agents)
        if team[0]["waits_for"] != []:
            return "adapters still waits for a layer that was not selected"
        return None

    results.append(check(
        "TEAM-01",
        "the team follows the answers and prunes unmet dependencies",
        team_endpoint_only,
    ))

    def error_catalog_write_only() -> Optional[str]:
        errors = validate_answers(answers_write_only(), config) + validate_cross_field(
            answers_write_only(), ["command"], config
        )
        if errors:
            return "; ".join(errors)
        team, _ = build_team(answers_write_only(), ["command"], config)
        agents = [entry["agent"] for entry in team]
        return expect(agents == ["application"], "expected only the application agent, got " + ", ".join(agents))

    results.append(check(
        "TEAM-02",
        "a write-only command needs no error catalog and stays on the application layer",
        error_catalog_write_only,
    ))

    results.append(check(
        "CROSS-01",
        "an endpoint in scope requires the endpoint_errors answer",
        lambda: expect(
            any("endpoint_errors" in error for error in validate_cross_field(answers_valid_without_errors(), ["endpoint"], config)),
            "missing endpoint_errors was accepted for an endpoint",
        ),
    ))

    results.append(check(
        "TRIGGER-01",
        "substrings inside other words do not trigger the grill",
        lambda: expect(
            detect_triggers("review the support page, latest changes", config) == [],
            "false triggers: " + ", ".join(detect_triggers("review the support page, latest changes", config)),
        ),
    ))

    results.append(check(
        "TRIGGER-02",
        "an HTTP endpoint triggers endpoint without implying downstream",
        lambda: expect(
            detect_triggers("add an HTTP endpoint to list products", config) == ["endpoint"],
            "got: " + ", ".join(detect_triggers("add an HTTP endpoint to list products", config)),
        ),
    ))

    results.append(check(
        "TRIGGER-03",
        "a prompt that declares a trivial change is skipped by the gate",
        lambda: expect(
            gate("fix a typo in the readme", config)["grill"] is False,
            "the gate ran the grill for a trivial change",
        ),
    ))

    def unique_question_ids() -> str:
        questions = questions_for_triggers(["command", "endpoint", "downstream"], config)
        ids = [question["id"] for question in questions]
        duplicated = sorted({question_id for question_id in ids if ids.count(question_id) > 1})
        return expect(not duplicated, "duplicated questions: " + ", ".join(duplicated))

    results.append(check(
        "QUESTION-01",
        "overlapping triggers never repeat a question",
        unique_question_ids,
    ))

    results.append(check(
        "QUESTION-02",
        "an unknown trigger is rejected instead of silently ignored",
        lambda: expect(
            raises(GrillRuleError, lambda: questions_for_triggers(["comand"], config)),
            "unknown trigger was accepted",
        ),
    ))

    results.append(check(
        "CONTRACT-05",
        "only AWAITING_APPROVAL with a result is readable",
        lambda: expect(
            result_is_readable("AWAITING_APPROVAL", valid_result())
            and not result_is_readable("IN_PROGRESS", valid_result())
            and not result_is_readable("APPROVED", valid_result())
            and not result_is_readable("REPROVED", valid_result())
            and not result_is_readable("COMPLETED", valid_result()),
            "the state gate accepted a phase consumers must not read",
        ),
    ))

    results.append(check(
        "INTEGRATION-01",
        "the runtime drives the grill from a persisted result to an approved planning phase",
        runtime_flow,
    ))

    failures = [entry for entry in results if entry["status"] == "fail"]
    print(json.dumps({
        "results": results,
        "passed": len(results) - len(failures),
        "failed": len(failures),
        "total": len(results),
    }, indent=2))
    sys.exit(1 if failures else 0)


def runtime_flow() -> Optional[str]:
    contract = json.loads(
        (FIXTURES_PATH / "grill-result-v1-valid.json").read_text(encoding="utf-8")
    )

    with tempfile.TemporaryDirectory(prefix="grill-me-eval-") as workspace:
        previous = os.environ.get("AGENT_RUNTIME_WORKSPACE")
        os.environ["AGENT_RUNTIME_WORKSPACE"] = workspace
        try:
            created = call_tool("workflow.create", {"prompt": "eval integration probe"})
            persisted = call_tool(
                "phase.setResult",
                {
                    "phaseId": created["phaseId"],
                    "workflowId": created["workflowId"],
                    "result": contract,
                },
            )
            if persisted.get("state") != "AWAITING_APPROVAL":
                return "phase.setResult left the phase in " + str(persisted.get("state"))

            approved = call_tool("phase.approve", {"workflowId": created["workflowId"]})
            if approved.get("newState") != "APPROVED":
                return "phase.approve left the phase in " + str(approved.get("newState"))

            advanced = call_tool(
                "phase.create",
                {"workflowId": created["workflowId"], "phaseType": "PLANNING"},
            )
            if advanced.get("phaseType") != "PLANNING" or advanced.get("state") != "IN_PROGRESS":
                return "phase.create did not append a planning phase"

            second = call_tool("workflow.create", {"prompt": "eval rejection probe"})
            call_tool(
                "phase.setResult",
                {
                    "phaseId": second["phaseId"],
                    "workflowId": second["workflowId"],
                    "result": contract,
                },
            )
            rejected = call_tool(
                "phase.reject",
                {
                    "workflowId": second["workflowId"],
                    "feedback": "endpoint_errors is missing the 404 entry",
                },
            )
            if rejected.get("newState") != "REPROVED":
                return "phase.reject left the phase in " + str(rejected.get("newState"))
        finally:
            if previous is None:
                os.environ.pop("AGENT_RUNTIME_WORKSPACE", None)
            else:
                os.environ["AGENT_RUNTIME_WORKSPACE"] = previous

    return None


def answers_valid_without_errors() -> dict:
    answers = read_fixture("answers-valid.json")
    answers.pop("endpoint_errors", None)
    return answers


def raises(expected, call) -> bool:
    try:
        call()
    except expected:
        return True
    return False


def load_module(filename: str):
    path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(filename.replace("-", "_").replace(".py", ""), path)
    if spec is None or spec.loader is None:
        raise ImportError("cannot load " + str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    main()
