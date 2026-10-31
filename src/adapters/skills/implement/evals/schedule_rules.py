"""Schedule rules: how waits_for becomes waves, and what the skill prints before it acts.

The schedule is the only concurrency decision implement makes, so it is derived from the
team alone: an agent with an empty waits_for runs in the first wave, every other agent
starts after the agents it waits for. These rules run the same function the skill runs,
plus the printed form of it.
"""

from __future__ import annotations

import copy
import tempfile
from pathlib import Path
from typing import Optional

from implement_rules import ImplementRuleError, schedule, schedule_lines
from .fixtures import plan_approved, rebind, run_schedule, write_plan

BASE_COMMIT = "0000000000000000000000000000000000000000"
from .harness import expect


def the_fixture_team_becomes_two_waves() -> Optional[str]:
    waves = [[agent for agent in wave["agents"]] for wave in schedule(plan_approved()["team"])]
    return expect(
        waves == [["domain"], ["application", "adapters"]],
        "the fixture team scheduled as " + str(waves),
    )


def an_empty_waits_for_runs_in_the_first_wave_in_parallel() -> Optional[str]:
    plan = plan_approved()
    waves = schedule(plan["team"])
    position = {agent: wave["wave"] for wave in waves for agent in wave["agents"]}
    lines = schedule_lines(plan)

    for entry in plan["team"]:
        agent = entry["agent"]
        line = next((line for line in lines if " | " + agent + " | " in line), None)
        if line is None:
            return "the printed schedule has no line for agent " + agent
        expected = "parallel" if not entry["waits_for"] else "sequential"
        if "mode: " + expected not in line:
            return "agent {agent} printed {line}, expected mode {mode}".format(
                agent=agent, line=line, mode=expected
            )
        if not entry["waits_for"] and position[agent] != 1:
            return "agent {agent} has no dependency but is not in the first wave".format(agent=agent)
        for dependency in entry["waits_for"]:
            if position[dependency] >= position[agent]:
                return "{agent} does not start after {dependency}".format(
                    agent=agent, dependency=dependency
                )
    return None


def a_waits_for_outside_the_team_is_refused() -> Optional[str]:
    team = copy.deepcopy(plan_approved()["team"])
    team[1]["waits_for"] = ["infra"]
    try:
        schedule(team)
    except ImplementRuleError as error:
        return expect(
            str(error).startswith("SCHEDULE_UNKNOWN_DEPENDENCY"),
            "the schedule failed with " + str(error),
        )
    return "a waits_for naming an agent outside the team was scheduled"


def a_dependency_cycle_is_refused() -> Optional[str]:
    team = copy.deepcopy(plan_approved()["team"])
    team[0]["waits_for"] = ["adapters"]
    try:
        schedule(team)
    except ImplementRuleError as error:
        return expect(
            str(error).startswith("SCHEDULE_CYCLE"),
            "the schedule failed with " + str(error),
        )
    return "a dependency cycle was scheduled"


def the_skill_prints_the_derived_schedule() -> Optional[str]:
    plan = plan_approved()
    with tempfile.TemporaryDirectory(prefix="implement-schedule-") as directory:
        path = write_plan(rebind(plan, Path(directory), base_commit=BASE_COMMIT), Path(directory))
        completed = run_schedule(path)
    return expect(
        completed.returncode == 0 and completed.stdout.splitlines() == schedule_lines(plan),
        "printed {stdout}; expected {expected}".format(
            stdout=completed.stdout.splitlines(), expected=schedule_lines(plan)
        ),
    )


def the_schedule_covers_every_step_once() -> Optional[str]:
    plan = plan_approved()
    covered = []
    for line in schedule_lines(plan):
        if "steps: " not in line:
            continue
        listed = line.rsplit("steps: ", 1)[1].strip()
        if listed == "none":
            continue
        covered.extend(int(order) for order in listed.split(", "))
    expected = sorted(step["order"] for step in plan["steps"])
    return expect(
        sorted(covered) == expected,
        "the schedule covers {covered}, the plan has {expected}".format(
            covered=covered, expected=expected
        ),
    )


def the_printed_schedule_refuses_a_step_outside_the_team() -> Optional[str]:
    plan = copy.deepcopy(plan_approved())
    plan["steps"][3]["agent"] = "infra"
    with tempfile.TemporaryDirectory(prefix="implement-schedule-") as directory:
        path = write_plan(rebind(plan, Path(directory), base_commit=BASE_COMMIT), Path(directory))
        completed = run_schedule(path)
    return expect(
        completed.returncode == 2 and "is not a team agent" in completed.stderr,
        "a plan with a step outside the team printed a schedule: {code} {stderr}".format(
            code=completed.returncode, stderr=completed.stderr.strip()
        ),
    )


def a_team_skill_outside_the_catalog_is_reported() -> Optional[str]:
    plan = plan_approved()
    with tempfile.TemporaryDirectory(prefix="implement-schedule-") as directory:
        path = write_plan(rebind(plan, Path(directory), base_commit=BASE_COMMIT), Path(directory))
        completed = run_schedule(path)
    missing = "create-aggregate"
    return expect(
        completed.returncode == 0
        and missing in completed.stderr
        and "is not a skill under src/adapters/skills" in completed.stderr,
        "a team skill with no directory was not reported: {code} {stderr}".format(
            code=completed.returncode, stderr=completed.stderr.strip()
        ),
    )


RULES = (
    ("SCHEDULE-01", "the fixture team becomes two waves", the_fixture_team_becomes_two_waves),
    ("SCHEDULE-02", "an empty waits_for runs in the first wave in parallel", an_empty_waits_for_runs_in_the_first_wave_in_parallel),
    ("SCHEDULE-03", "a waits_for outside the team is refused", a_waits_for_outside_the_team_is_refused),
    ("SCHEDULE-04", "a dependency cycle is refused", a_dependency_cycle_is_refused),
    ("SCHEDULE-05", "the skill prints the derived schedule", the_skill_prints_the_derived_schedule),
    ("SCHEDULE-06", "the schedule covers every step exactly once", the_schedule_covers_every_step_once),
    ("SCHEDULE-07", "the printed schedule refuses a step outside the team", the_printed_schedule_refuses_a_step_outside_the_team),
    ("SCHEDULE-08", "a team skill with no directory is reported, not skipped", a_team_skill_outside_the_catalog_is_reported),
)
