"""Team rules: which layers enter the team and how dependencies are pruned."""

from __future__ import annotations

from typing import Optional

from grill_rules import build_team

from .fixtures import CONFIG, answers_endpoint_only, answers_write_only
from .harness import expect


def follows_the_answers_and_prunes_unmet_dependencies() -> Optional[str]:
    team, _ = build_team(answers_endpoint_only(), ["endpoint"], CONFIG)
    agents = [entry["agent"] for entry in team]

    if agents != ["adapters"]:
        return "expected only the adapters agent, got " + ", ".join(agents)
    if team[0]["waits_for"] != []:
        return "adapters still waits for a layer that was not selected"

    return None


def keeps_a_write_only_command_on_the_application_layer() -> Optional[str]:
    team, _ = build_team(answers_write_only(), ["command"], CONFIG)
    agents = [entry["agent"] for entry in team]

    return expect(
        agents == ["application"],
        "expected only the application agent, got " + ", ".join(agents),
    )


RULES = (
    ("TEAM-01", "the team follows the answers and prunes unmet dependencies", follows_the_answers_and_prunes_unmet_dependencies),
    ("TEAM-02", "a write-only command stays on the application layer", keeps_a_write_only_command_on_the_application_layer),
)
