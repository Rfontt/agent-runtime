"""Integration rules: the implemented plan against the real runtime and a real Go module.

Each rule opens a throwaway workflow workspace and a throwaway governed module, so the
eval never writes into the project being implemented. The rules fail - not skip - when the
runtime cannot be reached: the skill is worthless if the runtime contract drifts.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Tuple

from implement_rules import load_config, verify_commands
from mcp_client import call_tool

from .fixtures import (
    IMPLEMENT_PHASE_ID,
    fixture_module,
    git_commit,
    plan_approved,
    rebind,
    run_resolve,
    run_schedule,
    run_script,
    run_step,
    write_module,
    write_plan,
)
from .harness import expect

CONFIG = load_config()


@contextmanager
def runtime_workspace() -> Iterator[str]:
    with tempfile.TemporaryDirectory(prefix="implement-eval-") as workspace:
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


def grill_source(workflow_id: str, phase_id: str) -> dict:
    return {
        "schemaVersion": 1,
        "workflowId": workflow_id,
        "phaseId": phase_id,
        "artifacts": [],
        "summary": "eval implement source",
    }


def planning_workflow(prompt: str) -> dict:
    created = call_tool("workflow.start", {"prompt": prompt})
    persisted = call_tool(
        "phase.setResult",
        {
            "phaseId": created["phaseId"],
            "workflowId": created["workflowId"],
            "result": grill_source(created["workflowId"], created["phaseId"]),
        },
    )
    if persisted.get("state") != "AWAITING_APPROVAL":
        raise AssertionError("phase.setResult left GRILLING in " + str(persisted.get("state")))

    approved = call_tool("phase.approve", {"workflowId": created["workflowId"]})
    if approved.get("newState") != "APPROVED":
        raise AssertionError("phase.approve left GRILLING in " + str(approved.get("newState")))

    advanced = call_tool("phase.advance", {"workflowId": created["workflowId"]})
    if advanced.get("phaseType") != "PLANNING":
        raise AssertionError("phase.advance did not add a PLANNING phase")

    return {
        "workflowId": created["workflowId"],
        "grillingPhaseId": created["phaseId"],
        "planningPhaseId": advanced["phaseId"],
    }


def module_in(workspace: str, prefix: str, variant: str = "default") -> Path:
    module = Path(tempfile.mkdtemp(prefix=prefix, dir=workspace)) / "module"
    write_module(module, variant=variant)
    git_commit(module)
    return module


def bound_plan(ids: dict, module: Path) -> dict:
    return rebind(
        plan_approved(),
        module,
        workflow_id=ids["workflowId"],
        phase_id=ids["planningPhaseId"],
        source_phase_id=ids["grillingPhaseId"],
    )


def implementing_workflow(workspace: str, prompt: str) -> Tuple[dict, Path, Path, dict]:
    ids = planning_workflow(prompt)
    module = module_in(workspace, "implement-module-")
    plan = bound_plan(ids, module)
    persisted = call_tool(
        "phase.setResult",
        {
            "phaseId": ids["planningPhaseId"],
            "workflowId": ids["workflowId"],
            "result": plan,
        },
    )
    if persisted.get("state") != "AWAITING_APPROVAL":
        raise AssertionError("phase.setResult left PLANNING in " + str(persisted.get("state")))

    approved = call_tool("phase.approve", {"workflowId": ids["workflowId"]})
    if approved.get("newState") != "APPROVED":
        raise AssertionError("phase.approve left PLANNING in " + str(approved.get("newState")))

    advanced = call_tool("phase.advance", {"workflowId": ids["workflowId"]})
    if advanced.get("phaseType") != "IMPLEMENTING":
        raise AssertionError("phase.advance did not add an IMPLEMENTING phase")

    ids["implementingPhaseId"] = advanced["phaseId"]
    directory = Path(tempfile.mkdtemp(prefix="implement-files-", dir=workspace))
    return ids, module, directory, plan


def last_phase(workflow_id: str) -> dict:
    workflow = call_tool("workflow.find", {"workflowId": workflow_id})
    return workflow["phases"][-1]


def an_approved_plan_resolves_and_lands_the_edit() -> Optional[str]:
    with runtime_workspace() as workspace:
        ids, module, directory, plan = implementing_workflow(workspace, "eval implement apply probe")
        path = write_plan(plan, directory)

        resolved = run_resolve(path)
        if resolved.returncode != 0:
            return "resolve-anchors refused the approved plan: " + (
                resolved.stdout + resolved.stderr
            ).strip()
        if resolved.stdout.count("| unique |") != 5:
            return "resolve-anchors did not report five unique anchors: " + resolved.stdout.strip()

        first = run_step(path, 1)
        second = run_step(path, 2)

        repository = (module / "internal/domain/product/repository.go").read_text(encoding="utf-8")
        present = {
            relative: (module / relative).is_file()
            for relative in ("internal/domain/cart/cart.go", "internal/domain/cart/cart_test.go")
        }
        gofmt = subprocess.run(
            [
                "gofmt",
                "-l",
                "internal/domain/cart/cart.go",
                "internal/domain/cart/cart_test.go",
                "internal/domain/product/repository.go",
            ],
            cwd=str(module),
            capture_output=True,
            text=True,
        )
        build = subprocess.run(["go", "build", "./..."], cwd=str(module), capture_output=True, text=True)

    if first.returncode != 0:
        return "run-step 1 failed: " + (first.stdout + first.stderr).strip()
    if second.returncode != 0:
        return "run-step 2 failed: " + (second.stdout + second.stderr).strip()
    for relative, exists in present.items():
        if not exists:
            return "run-step did not create " + relative
    if "Save(ctx context.Context, product Product) error" not in repository:
        return "the interface method did not land in the repository port"
    if "errors.New" not in repository:
        return "the replaced symbol body did not land in the repository port"
    if gofmt.stdout.strip():
        return "gofmt would reformat " + gofmt.stdout.strip()
    if build.returncode != 0:
        return "go build failed after the steps: " + build.stderr.strip()
    return None


def an_awaiting_approval_planning_phase_is_refused() -> Optional[str]:
    with runtime_workspace() as workspace:
        ids = planning_workflow("eval implement awaiting probe")
        module = module_in(workspace, "implement-module-")
        call_tool(
            "phase.setResult",
            {
                "phaseId": ids["planningPhaseId"],
                "workflowId": ids["workflowId"],
                "result": bound_plan(ids, module),
            },
        )
        completed = run_script("read-plan-result.py", [ids["workflowId"]], workspace=workspace)

    return expect(
        completed.returncode == 3 and "PLANNING_NOT_APPROVED" in completed.stderr,
        "an AWAITING_APPROVAL plan was read: {code} {stderr}".format(
            code=completed.returncode, stderr=completed.stderr.strip()
        ),
    )


def a_reproved_planning_phase_is_refused() -> Optional[str]:
    with runtime_workspace() as workspace:
        ids = planning_workflow("eval implement reproved probe")
        module = module_in(workspace, "implement-module-")
        call_tool(
            "phase.setResult",
            {
                "phaseId": ids["planningPhaseId"],
                "workflowId": ids["workflowId"],
                "result": bound_plan(ids, module),
            },
        )
        rejected = call_tool(
            "phase.reject", {"workflowId": ids["workflowId"], "feedback": "the plan is stale"}
        )
        if rejected.get("newState") != "REPROVED":
            return "phase.reject left PLANNING in " + str(rejected.get("newState"))
        completed = run_script("read-plan-result.py", [ids["workflowId"]], workspace=workspace)

    return expect(
        completed.returncode == 3 and "PLANNING_NOT_APPROVED" in completed.stderr,
        "a REPROVED plan was read: {code} {stderr}".format(
            code=completed.returncode, stderr=completed.stderr.strip()
        ),
    )


def an_approved_phase_without_a_plan_is_refused() -> Optional[str]:
    with runtime_workspace() as workspace:
        ids = planning_workflow("eval implement empty plan probe")
        call_tool(
            "phase.setResult",
            {
                "phaseId": ids["planningPhaseId"],
                "workflowId": ids["workflowId"],
                "result": {"schemaVersion": 1, "summary": "a plan without a team"},
            },
        )
        call_tool("phase.approve", {"workflowId": ids["workflowId"]})
        completed = run_script("read-plan-result.py", [ids["workflowId"]], workspace=workspace)

    return expect(
        completed.returncode == 3 and "PLAN_RESULT_MISSING" in completed.stderr,
        "a plan without the contract was read: {code} {stderr}".format(
            code=completed.returncode, stderr=completed.stderr.strip()
        ),
    )


def a_workflow_without_planning_is_refused() -> Optional[str]:
    with runtime_workspace() as workspace:
        created = call_tool("workflow.start", {"prompt": "eval implement no planning probe"})
        call_tool(
            "phase.setResult",
            {
                "phaseId": created["phaseId"],
                "workflowId": created["workflowId"],
                "result": grill_source(created["workflowId"], created["phaseId"]),
            },
        )
        call_tool("phase.approve", {"workflowId": created["workflowId"]})
        completed = run_script("read-plan-result.py", [created["workflowId"]], workspace=workspace)

    return expect(
        completed.returncode == 3 and "NO_PLANNING_PHASE" in completed.stderr,
        "a workflow without PLANNING was read: {code} {stderr}".format(
            code=completed.returncode, stderr=completed.stderr.strip()
        ),
    )


def a_moved_head_is_refused_until_drift_is_allowed() -> Optional[str]:
    with fixture_module() as module:
        with tempfile.TemporaryDirectory(prefix="implement-drift-") as directory:
            plan = rebind(plan_approved(), module)
            path = write_plan(plan, Path(directory))
            git_commit(module, "drift")
            refused = run_resolve(path)
            allowed = run_resolve(path, "--allow-drift")

    if refused.returncode != 1 or "DRIFT" not in refused.stderr:
        return "a plan authored at an older commit was resolved: {code} {stderr}".format(
            code=refused.returncode, stderr=refused.stderr.strip()
        )
    if allowed.returncode != 0:
        return "drift was allowed but the anchors did not resolve: " + allowed.stderr.strip()
    return expect(
        "drift: re-resolving" in allowed.stderr,
        "the re-resolution did not report the drift it accepted",
    )


def a_stale_anchor_is_refused_and_nothing_is_edited() -> Optional[str]:
    with fixture_module(variant="renamed") as module:
        with tempfile.TemporaryDirectory(prefix="implement-stale-") as directory:
            plan = rebind(plan_approved(), module)
            path = write_plan(plan, Path(directory))
            before = (module / "internal/domain/product/repository.go").read_text(encoding="utf-8")
            resolved = run_resolve(path)
            stepped = run_step(path, 2)
            after = (module / "internal/domain/product/repository.go").read_text(encoding="utf-8")

    if resolved.returncode != 1 or "missing" not in resolved.stdout:
        return "a stale anchor was reported as resolved: {code} {stdout}".format(
            code=resolved.returncode, stdout=resolved.stdout.strip()
        )
    if stepped.returncode != 1 or "ANCHOR_MISSING" not in stepped.stderr:
        return "run-step executed a step with a stale anchor: {code} {stderr}".format(
            code=stepped.returncode, stderr=stepped.stderr.strip()
        )
    return expect(
        before == after,
        "the repository port was edited although its anchor no longer resolves",
    )


def a_missing_template_stops_the_step() -> Optional[str]:
    with fixture_module() as module:
        with tempfile.TemporaryDirectory(prefix="implement-template-") as directory:
            plan = rebind(plan_approved(), module)
            plan["steps"][0]["new_files"][0]["kind"] = "di"
            path = write_plan(plan, Path(directory))
            completed = run_step(path, 1)
            created = (module / "internal/domain/cart").exists()

    if completed.returncode != 1 or "TEMPLATE_MISSING" not in completed.stderr:
        return "a missing template did not stop the step: {code} {stderr}".format(
            code=completed.returncode, stderr=completed.stderr.strip()
        )
    return expect(not created, "the step created files although its template was missing")


def a_failing_acceptance_stops_the_step() -> Optional[str]:
    with fixture_module() as module:
        with tempfile.TemporaryDirectory(prefix="implement-acceptance-") as directory:
            plan = rebind(plan_approved(), module)
            plan["steps"][0]["acceptance"][0] = "cat internal/domain/cart/absent.go"
            path = write_plan(plan, Path(directory))
            completed = run_step(path, 1)
            draft = json.loads(Path(str(path) + ".result.json").read_text(encoding="utf-8"))
            persisted = run_script(
                "set-implement-result.py",
                [
                    IMPLEMENT_PHASE_ID,
                    plan["workflowId"],
                    "--plan",
                    path,
                    "--file",
                    str(path) + ".result.json",
                ],
            )

    if completed.returncode != 1:
        return "a failing acceptance command did not fail the step: exit " + str(completed.returncode)
    if "acceptance: step 1 line 1 failed" not in completed.stderr:
        return "the failing acceptance line was not printed: " + completed.stderr.strip()
    if draft["steps"][0]["status"] != "failed":
        return "the draft recorded the step as " + str(draft["steps"][0]["status"])
    return expect(
        persisted.returncode == 2 and "DRAFT_INCOMPLETE" in persisted.stderr,
        "a draft with a failed step was persisted: {code} {stderr}".format(
            code=persisted.returncode, stderr=persisted.stderr.strip()
        ),
    )


def runs_the_whole_pipeline() -> Optional[str]:
    with runtime_workspace() as workspace:
        ids, module, directory, plan = implementing_workflow(workspace, "eval implement pipeline probe")

        read = run_script("read-plan-result.py", [ids["workflowId"]], workspace=workspace)
        if read.returncode != 0:
            return "read-plan-result exited {code}: {stderr}".format(
                code=read.returncode, stderr=read.stderr.strip()
            )
        printed = json.loads(read.stdout)
        if printed != plan:
            return "read-plan-result printed a plan that is not the approved one"

        path = write_plan(printed, directory)
        resolved = run_resolve(path)
        if resolved.returncode != 0:
            return "resolve-anchors refused the approved plan: " + resolved.stderr.strip()

        scheduled = run_schedule(path)
        if scheduled.returncode != 0 or "wave 2" not in scheduled.stdout:
            return "the schedule was not printed: " + (scheduled.stdout + scheduled.stderr).strip()

        for step in plan["steps"]:
            completed = run_step(path, step["order"])
            if completed.returncode != 0:
                return "run-step {order} failed: {detail}".format(
                    order=step["order"], detail=(completed.stdout + completed.stderr).strip()
                )

        for layer in ("domain", "application", "adapters"):
            for command in verify_commands(CONFIG, layer):
                finished = subprocess.run(command, cwd=str(module), capture_output=True, text=True)
                if finished.returncode != 0:
                    return "layer {layer} failed {command}: {detail}".format(
                        layer=layer, command=" ".join(command), detail=finished.stderr.strip()
                    )

        draft = str(path) + ".result.json"
        persisted = run_script(
            "set-implement-result.py",
            [
                ids["implementingPhaseId"],
                ids["workflowId"],
                "--plan",
                path,
                "--file",
                draft,
            ],
            workspace=workspace,
        )
        if persisted.returncode != 0:
            return "set-implement-result exited {code}: {stderr}".format(
                code=persisted.returncode, stderr=persisted.stderr.strip()
            )

        phase = last_phase(ids["workflowId"])

    if phase.get("state") != "AWAITING_APPROVAL":
        return "the IMPLEMENTING phase is " + str(phase.get("state"))
    result = phase.get("result") or {}
    if (result.get("summary") or {}).get("steps") != len(plan["steps"]):
        return "the result recorded {recorded} of {expected} steps".format(
            recorded=(result.get("summary") or {}).get("steps"), expected=len(plan["steps"])
        )
    if (result.get("summary") or {}).get("failed") != 0:
        return "the result recorded failed steps"
    return None


def a_partial_draft_is_refused() -> Optional[str]:
    with fixture_module() as module:
        with tempfile.TemporaryDirectory(prefix="implement-partial-") as directory:
            plan = rebind(plan_approved(), module)
            path = write_plan(plan, Path(directory))
            stepped = run_step(path, 1)
            persisted = run_script(
                "set-implement-result.py",
                [
                    IMPLEMENT_PHASE_ID,
                    plan["workflowId"],
                    "--plan",
                    path,
                    "--file",
                    str(path) + ".result.json",
                ],
            )

    if stepped.returncode != 0:
        return "run-step 1 failed: " + (stepped.stdout + stepped.stderr).strip()
    return expect(
        persisted.returncode == 2 and "DRAFT_INCOMPLETE" in persisted.stderr,
        "a draft covering one of five steps was persisted: {code} {stderr}".format(
            code=persisted.returncode, stderr=persisted.stderr.strip()
        ),
    )


RULES = (
    ("INTEGRATION-01", "an approved plan resolves and its edits land in the module", an_approved_plan_resolves_and_lands_the_edit),
    ("INTEGRATION-02", "a PLANNING phase in AWAITING_APPROVAL is refused", an_awaiting_approval_planning_phase_is_refused),
    ("INTEGRATION-03", "a REPROVED PLANNING phase is refused", a_reproved_planning_phase_is_refused),
    ("INTEGRATION-04", "an approved phase without the plan contract is refused", an_approved_phase_without_a_plan_is_refused),
    ("INTEGRATION-05", "a workflow without a PLANNING phase is refused", a_workflow_without_planning_is_refused),
    ("INTEGRATION-06", "a moved HEAD is refused until --allow-drift re-resolves", a_moved_head_is_refused_until_drift_is_allowed),
    ("INTEGRATION-07", "a stale anchor is refused and nothing is edited", a_stale_anchor_is_refused_and_nothing_is_edited),
    ("INTEGRATION-08", "a missing template stops the step before any write", a_missing_template_stops_the_step),
    ("INTEGRATION-09", "a failing acceptance command stops the step and blocks the persist", a_failing_acceptance_stops_the_step),
    ("INTEGRATION-10", "read, resolve, schedule, every step, every layer and the persist reach AWAITING_APPROVAL", runs_the_whole_pipeline),
    ("INTEGRATION-11", "a draft that does not cover every plan step is refused", a_partial_draft_is_refused),
)
