"""Team rules: which agents the plan may dispatch and how their dependencies collapse.

The grill shipped these rules; the plan keeps them, because the team block is the same
contract, and adds the cross-check between the steps and the agents.
"""

from __future__ import annotations

import copy
from typing import Optional

from plan_rules import LAYERS, load_config, relation_errors, team_from_config

from .fixtures import plan_valid, source_v2
from .harness import expect

CONFIG = load_config()


def _without(layer: str, plan: dict) -> dict:
    trimmed = copy.deepcopy(plan)
    trimmed["team"] = [entry for entry in trimmed["team"] if entry["agent"] != layer]
    return trimmed


def a_waits_for_outside_the_team_fails() -> Optional[str]:
    plan = _without("adapters", plan_valid())
    plan["team"][1]["waits_for"] = ["domain", "adapters"]
    errors, _ = relation_errors(source_v2(), plan, CONFIG)
    return expect(
        any("waits_for" in error for error in errors),
        "a waits_for naming a layer that is not in the team was accepted",
    )


def a_step_agent_outside_the_team_fails() -> Optional[str]:
    plan = _without("adapters", plan_valid())
    errors, _ = relation_errors(source_v2(), plan, CONFIG)
    return expect(
        any("steps[3].agent" in error for error in errors),
        "a step whose agent is not in the team was accepted",
    )


def a_step_artifact_outside_the_source_fails() -> Optional[str]:
    plan = copy.deepcopy(plan_valid())
    plan["steps"][0]["artifact"] = "Invoice"
    errors, _ = relation_errors(source_v2(), plan, CONFIG)
    return expect(
        any("steps[0].artifact" in error for error in errors),
        "a step naming an artifact the source does not carry was accepted",
    )


def an_unknown_catalog_skill_only_warns() -> Optional[str]:
    plan = copy.deepcopy(plan_valid())
    plan["team"][0]["skills"] = plan["team"][0]["skills"] + ["deploy-database"]
    errors, warnings = relation_errors(source_v2(), plan, CONFIG)
    return expect(
        not errors and any("deploy-database" in warning for warning in warnings),
        "a skill name that is not under src/adapters/skills was not reported as a warning",
    )


def the_team_matches_the_layer_config() -> Optional[str]:
    expected = team_from_config(CONFIG)
    plan = plan_valid()
    return expect(
        plan["team"] == expected,
        "the plan team does not match the layer_skills configuration",
    )


def the_layer_config_is_self_consistent() -> Optional[str]:
    for layer in CONFIG["layers"]:
        entry = CONFIG["layer_skills"].get(layer)
        if entry is None:
            return "layer {layer} has no layer_skills entry".format(layer=layer)
        if entry["waits_for"] and not set(entry["waits_for"]) <= set(CONFIG["layers"]):
            return "layer {layer} waits for a layer that does not exist".format(layer=layer)
        if not entry["skills"]:
            return "layer {layer} lists no skills".format(layer=layer)
    team = team_from_config(CONFIG)
    return expect(
        len(team) == len(LAYERS) and all(entry["agent"] == entry["layer"] for entry in team),
        "the configured team does not cover the three layers",
    )


RULES = (
    ("TEAM-01", "a waits_for naming a layer outside the team is rejected", a_waits_for_outside_the_team_fails),
    ("TEAM-02", "a step whose agent is not in the team is rejected", a_step_agent_outside_the_team_fails),
    ("TEAM-03", "a step naming an artifact the source does not carry is rejected", a_step_artifact_outside_the_source_fails),
    ("TEAM-04", "a skill outside the catalog warns instead of failing", an_unknown_catalog_skill_only_warns),
    ("TEAM-05", "the plan team matches the layer configuration", the_team_matches_the_layer_config),
    ("TEAM-06", "the layer configuration is self consistent", the_layer_config_is_self_consistent),
)
