"""Lane-plan rules: waves, bases and the failures that must stay closed."""

from __future__ import annotations

from typing import Dict, List, Optional

from lane_plan import LanePlanError, build

from .harness import expect, raises

WORKFLOW_ID = "7f1c1b1e-0000-4000-8000-000000000001"
PHASE_ID = "7f1c1b1e-0000-4000-8000-000000000003"
SOURCE_ID = "7f1c1b1e-0000-4000-8000-000000000002"


def _member(name: str, waits: List[str]) -> Dict[str, object]:
    return {"agent": name, "layer": name, "kinds": ["aggregate"], "waitsFor": waits}


def _task(order: int, agent: str) -> Dict[str, object]:
    return {"order": order, "layer": agent, "agent": agent, "goal": "g", "acceptance": ["true"], "files": [], "tests": []}


def _plan(team: List[dict], tasks: List[dict]) -> Dict[str, object]:
    return {
        "workflowId": WORKFLOW_ID,
        "phaseId": PHASE_ID,
        "sourcePhaseId": SOURCE_ID,
        "target": {"root": "/tmp/project", "baseCommit": "abc1234"},
        "team": team,
        "tasks": tasks,
    }


def _chain() -> Dict[str, object]:
    return _plan(
        [_member("domain", []), _member("application", ["domain"]), _member("adapters", ["application"])],
        [_task(1, "domain"), _task(2, "application"), _task(3, "adapters")],
    )


def _built(plan: Dict[str, object]) -> Dict[str, object]:
    return build(plan, "feat/withdraw", "/tmp/project", "/tmp/project-wt", "main")


def three_lanes_in_three_waves() -> Optional[str]:
    result = _built(_chain())
    return expect(result["waves"] == [["domain"], ["application"], ["adapters"]], "waves: " + str(result["waves"]))


def the_first_wave_starts_from_the_target_branch() -> Optional[str]:
    lanes = {lane["name"]: lane for lane in _built(_chain())["lanes"]}
    return expect(lanes["domain"]["base"] == "main", "domain base: " + str(lanes["domain"]["base"]))


def a_lane_bases_on_the_branch_it_waits_for() -> Optional[str]:
    lanes = {lane["name"]: lane for lane in _built(_chain())["lanes"]}
    return expect(
        lanes["adapters"]["base"] == lanes["application"]["branch"],
        "adapters base: " + str(lanes["adapters"]["base"]),
    )


def independent_lanes_share_a_wave() -> Optional[str]:
    plan = _plan(
        [_member("domain", []), _member("query", [])],
        [_task(1, "domain"), _task(2, "query")],
    )
    result = _built(plan)
    return expect(result["waves"] == [["domain", "query"]], "waves: " + str(result["waves"]))


def merge_order_follows_the_waves() -> Optional[str]:
    return expect(_built(_chain())["mergeOrder"] == ["domain", "application", "adapters"], "merge order changed")


def tasks_are_attached_to_their_lane() -> Optional[str]:
    lanes = {lane["name"]: lane for lane in _built(_chain())["lanes"]}
    return expect(lanes["application"]["tasks"] == [2], "application tasks: " + str(lanes["application"]["tasks"]))


def an_unknown_dependency_is_rejected() -> Optional[str]:
    plan = _plan([_member("domain", []), _member("application", ["infra"])], [_task(1, "domain"), _task(2, "application")])
    return expect(raises(LanePlanError, lambda: _built(plan)), "an unknown dependency was accepted")


def a_cycle_is_rejected() -> Optional[str]:
    plan = _plan(
        [_member("domain", ["application"]), _member("application", ["domain"])],
        [_task(1, "domain"), _task(2, "application")],
    )
    return expect(raises(LanePlanError, lambda: _built(plan)), "a dependency cycle was accepted")


def a_lane_without_a_task_is_rejected() -> Optional[str]:
    plan = _plan([_member("domain", []), _member("application", [])], [_task(1, "domain")])
    return expect(raises(LanePlanError, lambda: _built(plan)), "a lane with no task was accepted")


def the_worktree_path_does_not_nest_a_branch() -> Optional[str]:
    lanes = {lane["name"]: lane for lane in _built(_chain())["lanes"]}
    path = str(lanes["domain"]["path"])
    return expect(path == "/tmp/project-wt/feat-withdraw/domain", "worktree path: " + path)


def a_dependent_lane_names_the_worktree_it_inherits() -> Optional[str]:
    lanes = {lane["name"]: lane for lane in _built(_chain())["lanes"]}
    return expect(
        lanes["application"].get("basePath") == lanes["domain"]["path"],
        "application basePath: " + str(lanes["application"].get("basePath")),
    )


RULES = (
    ("LANE-01", "three dependent lanes land in three waves", three_lanes_in_three_waves),
    ("LANE-02", "the first wave starts from the target branch", the_first_wave_starts_from_the_target_branch),
    ("LANE-03", "a lane bases on the branch it waits for", a_lane_bases_on_the_branch_it_waits_for),
    ("LANE-04", "independent lanes share a wave", independent_lanes_share_a_wave),
    ("LANE-05", "merge order follows the waves", merge_order_follows_the_waves),
    ("LANE-06", "tasks are attached to their lane", tasks_are_attached_to_their_lane),
    ("LANE-07", "an unknown dependency is rejected", an_unknown_dependency_is_rejected),
    ("LANE-08", "a dependency cycle is rejected", a_cycle_is_rejected),
    ("LANE-09", "a lane without a task is rejected", a_lane_without_a_task_is_rejected),
    ("LANE-10", "the worktree path does not nest a branch", the_worktree_path_does_not_nest_a_branch),
    ("LANE-11", "a dependent lane names the worktree it inherits", a_dependent_lane_names_the_worktree_it_inherits),
)
