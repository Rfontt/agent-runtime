"""Integration rules: the plan pipeline against the real MCP server and a real Go module.

Each rule opens a throwaway workflow workspace and a throwaway governed module, so the
eval never writes into the project being planned. The rules fail - not skip - when the
runtime cannot be reached: the skill is worthless if the runtime contract drifts.
"""

from __future__ import annotations

import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Tuple

from mcp_client import call_tool

from .fixtures import (
    git_commit,
    plan_valid,
    rebind,
    run_script,
    run_validate,
    run_verify,
    source_v1,
    source_v2,
    write_module,
    write_plan,
)


@contextmanager
def runtime_workspace() -> Iterator[str]:
    with tempfile.TemporaryDirectory(prefix="plan-eval-") as workspace:
        previous = os.environ.get("AGENT_RUNTIME_WORKSPACE")
        previous_cwd = os.getcwd()
        os.environ["AGENT_RUNTIME_WORKSPACE"] = workspace
        os.chdir(workspace)
        try:
            yield workspace
        finally:
            os.chdir(previous_cwd)
            if previous is None:
                os.environ.pop("AGENT_RUNTIME_WORKSPACE", None)
            else:
                os.environ["AGENT_RUNTIME_WORKSPACE"] = previous


def source_result(workflow_id: str, phase_id: str) -> dict:
    source = source_v2()
    source["workflowId"] = workflow_id
    source["phaseId"] = phase_id
    return source


def start_planning_phase(prompt: str) -> dict:
    created = call_tool("workflow.start", {"prompt": prompt})
    persisted = call_tool(
        "phase.setResult",
        {
            "phaseId": created["phaseId"],
            "workflowId": created["workflowId"],
            "result": source_result(created["workflowId"], created["phaseId"]),
        },
    )
    if persisted.get("state") != "AWAITING_APPROVAL":
        raise AssertionError("phase.setResult left the phase in " + str(persisted.get("state")))

    approved = call_tool("phase.approve", {"workflowId": created["workflowId"]})
    if approved.get("newState") != "APPROVED":
        raise AssertionError("phase.approve left the phase in " + str(approved.get("newState")))

    advanced = call_tool("phase.advance", {"workflowId": created["workflowId"]})
    if advanced.get("phaseType") != "PLANNING":
        raise AssertionError("phase.advance did not add a PLANNING phase")

    return {
        "workflowId": created["workflowId"],
        "grillingPhaseId": created["phaseId"],
        "planningPhaseId": advanced["phaseId"],
    }


def planning_workflow(workspace: str, prompt: str) -> Tuple[dict, Path, Path]:
    ids = start_planning_phase(prompt)
    module = Path(tempfile.mkdtemp(prefix="plan-module-", dir=workspace)) / "module"
    write_module(module)
    git_commit(module)
    plan_directory = Path(tempfile.mkdtemp(prefix="plan-files-", dir=workspace))
    return ids, module, plan_directory


def authored_plan(ids: dict, module: Path, plan_directory: Path) -> Tuple[dict, Path]:
    plan = rebind(
        plan_valid(),
        module,
        workflow_id=ids["workflowId"],
        phase_id=ids["planningPhaseId"],
        source_phase_id=ids["grillingPhaseId"],
    )
    return plan, write_plan(plan, plan_directory)


def last_phase(workflow_id: str) -> dict:
    workflow = call_tool("workflow.find", {"workflowId": workflow_id})
    return workflow["phases"][-1]


def reads_the_approved_source() -> Optional[str]:
    with runtime_workspace() as workspace:
        ids = start_planning_phase("eval plan read probe")
        gate = run_script("read-previous-phase.py", [ids["workflowId"], "--gate"], workspace=workspace)
        completed = run_script("read-previous-phase.py", [ids["workflowId"]], workspace=workspace)

    if gate.returncode != 0:
        return "the gate rejected an approved workflow: {stderr}".format(stderr=gate.stderr.strip())
    if ids["planningPhaseId"] not in gate.stdout:
        return "the gate did not report the PLANNING phase: " + gate.stdout.strip()
    if completed.returncode != 0:
        return "read-previous-phase exited {code}: {stderr}".format(
            code=completed.returncode, stderr=completed.stderr.strip()
        )
    printed = json.loads(completed.stdout)
    if printed.get("schemaVersion") != 2:
        return "read-previous-phase printed schemaVersion " + str(printed.get("schemaVersion"))
    if len(printed.get("artifacts") or []) != 5:
        return "read-previous-phase printed artifacts: " + json.dumps(printed.get("artifacts"))
    return None


def reads_a_legacy_source() -> Optional[str]:
    with runtime_workspace() as workspace:
        created = call_tool("workflow.start", {"prompt": "eval plan legacy probe"})
        source = source_v1()
        source["workflowId"] = created["workflowId"]
        source["phaseId"] = created["phaseId"]
        call_tool(
            "phase.setResult",
            {
                "phaseId": created["phaseId"],
                "workflowId": created["workflowId"],
                "result": source,
            },
        )
        call_tool("phase.approve", {"workflowId": created["workflowId"]})
        call_tool("phase.advance", {"workflowId": created["workflowId"]})

        completed = run_script("read-previous-phase.py", [created["workflowId"]], workspace=workspace)
        module = Path(tempfile.mkdtemp(prefix="plan-legacy-", dir=workspace)) / "module"
        write_module(module)
        git_commit(module)
        scaffolded = run_script(
            "scaffold-plan.py",
            ["--workflow-id", created["workflowId"], "--target", module],
            workspace=workspace,
        )

    if completed.returncode != 0:
        return "a legacy v1 source was refused: {stderr}".format(stderr=completed.stderr.strip())
    if "legacy schemaVersion 1" not in completed.stderr:
        return "the legacy source did not warn on stderr"
    if json.loads(completed.stdout).get("schemaVersion") != 1:
        return "read-previous-phase did not print the legacy payload"
    if scaffolded.returncode != 3 or "no artifacts" not in scaffolded.stderr:
        return "the scaffold planned a legacy source: {code} {stderr}".format(
            code=scaffolded.returncode, stderr=scaffolded.stderr.strip()
        )
    return None


def runs_the_whole_pipeline() -> Optional[str]:
    with runtime_workspace() as workspace:
        ids, module, plan_directory = planning_workflow(workspace, "eval plan pipeline probe")

        scaffolded = run_script(
            "scaffold-plan.py", ["--workflow-id", ids["workflowId"], "--target", module], workspace=workspace
        )
        if scaffolded.returncode != 0:
            return "scaffold-plan exited {code}: {stderr}".format(
                code=scaffolded.returncode, stderr=scaffolded.stderr.strip()
            )
        skeleton = json.loads(scaffolded.stdout)
        if skeleton["phaseId"] != ids["planningPhaseId"] or skeleton["sourcePhaseId"] != ids["grillingPhaseId"]:
            return "the scaffold bound the wrong phases"

        plan, plan_path = authored_plan(ids, module, plan_directory)
        drift = scaffold_drift(skeleton, plan)
        if drift is not None:
            return drift

        validated = run_validate(plan, plan_directory, workspace=workspace)
        if validated.returncode != 0:
            return "validate-plan rejected the authored plan: " + validated.stderr.strip()

        verified = run_verify(plan, plan_directory, workspace=workspace)
        if verified.returncode != 0:
            return "verify-plan rejected the authored plan: " + (verified.stdout + verified.stderr).strip()

        persisted = run_script(
            "set-plan-result.py",
            [ids["planningPhaseId"], ids["workflowId"], "--file", plan_path],
            workspace=workspace,
        )
        if persisted.returncode != 0:
            return "set-plan-result exited {code}: {stderr}".format(
                code=persisted.returncode, stderr=persisted.stderr.strip()
            )

        phase = last_phase(ids["workflowId"])

    if phase.get("state") != "AWAITING_APPROVAL":
        return "the plan phase is " + str(phase.get("state")) + ", not AWAITING_APPROVAL"
    return None


def scaffold_drift(skeleton: dict, plan: dict) -> Optional[str]:
    authored = {
        (entry["path"], entry["anchor"])
        for step in plan["steps"]
        for entry in step["updates"]
    }
    for step in skeleton["steps"]:
        if not step["new_files"] and not step["updates"]:
            return "the scaffold left artifact {artifact} without coordinates".format(artifact=step["artifact"])
        for entry in step["updates"]:
            if (entry["path"], entry["anchor"]) not in authored:
                return "the scaffold resolved an anchor the plan does not edit: " + entry["path"]
    return None


def advances_to_implementing() -> Optional[str]:
    with runtime_workspace() as workspace:
        ids, module, plan_directory = planning_workflow(workspace, "eval plan advance probe")
        plan, plan_path = authored_plan(ids, module, plan_directory)

        persisted = run_script(
            "set-plan-result.py",
            [ids["planningPhaseId"], ids["workflowId"], "--file", plan_path],
            workspace=workspace,
        )
        if persisted.returncode != 0:
            return "set-plan-result exited {code}: {stderr}".format(
                code=persisted.returncode, stderr=persisted.stderr.strip()
            )

        advanced = run_script("approve-and-advance.py", [ids["workflowId"]], workspace=workspace)
        if advanced.returncode != 0:
            return "approve-and-advance exited {code}: {stderr}".format(
                code=advanced.returncode, stderr=advanced.stderr.strip()
            )
        payloads = json.loads(advanced.stdout)
        workflow = call_tool("workflow.find", {"workflowId": ids["workflowId"]})

    if payloads["approved"]["newState"] != "APPROVED":
        return "the plan phase was not approved"
    if payloads["advanced"]["phaseType"] != "IMPLEMENTING":
        return "the workflow advanced to " + str(payloads["advanced"].get("phaseType"))
    if not any(phase["phaseType"] == "IMPLEMENTING" for phase in workflow["phases"]):
        return "the workflow has no IMPLEMENTING phase"
    return None


RULES = (
    ("INTEGRATION-01", "read-previous-phase prints the approved v2 source with its artifacts", reads_the_approved_source),
    ("INTEGRATION-02", "a legacy v1 source is read with a warning and never planned", reads_a_legacy_source),
    ("INTEGRATION-03", "scaffold, validate, verify and persist reach AWAITING_APPROVAL", runs_the_whole_pipeline),
    ("INTEGRATION-04", "approve-and-advance moves the accepted plan to IMPLEMENTING", advances_to_implementing),
)
