"""Deterministic plan rules: coordinates, artifacts, anchors, corrections and team checks.

Every script of this skill reads its layout, anchors and team from references/plan.json
through this module, so planning behaviour changes in one file and no script owns a rule.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

SKILL_ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = SKILL_ROOT / "references" / "plan.json"
SCHEMA_PATH = SKILL_ROOT / "references" / "plan-result-v1.schema.json"
FIXTURES_PATH = SKILL_ROOT / "references" / "fixtures"

LAYERS = ("domain", "application", "adapters")
GRILLING = "GRILLING"
PLANNING = "PLANNING"
IMPLEMENTING = "IMPLEMENTING"
SOURCE_STATE = "APPROVED"

UNIQUE = "unique"
AMBIGUOUS = "ambiguous"
MISSING = "missing"

NEW_FILE = "new_file"
UPDATE = "update"

GOVERNED_FIELDS = ("errorCatalog", "isolation")
SHA = re.compile(r"^[0-9a-f]{7,40}$")


class PlanRuleError(Exception):
    """Raised when an input violates a plan rule."""


def load_config(path: Optional[Path] = None) -> dict:
    return json.loads(Path(path or CONFIG_PATH).read_text(encoding="utf-8"))


def load_plan(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def layer_index(layer: str, config: dict) -> int:
    layers = list(config.get("layers", LAYERS))
    return layers.index(layer) if layer in layers else len(layers)


def snake_case(name: str) -> str:
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name)
    spaced = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", "_", spaced)
    return spaced.replace("-", "_").replace(" ", "_").lower()


def pascal_case(name: str) -> str:
    return "".join(part[:1].upper() + part[1:] for part in re.split(r"[_\-\s]+", name) if part)


def render(template: str, artifact: dict) -> str:
    name = str(artifact.get("name", ""))
    values = {
        "slug": str(artifact.get("slug") or snake_case(name)),
        "name": name,
        "name_snake": snake_case(name),
        "name_pascal": pascal_case(name),
    }
    try:
        return template.format(**values)
    except (KeyError, IndexError):
        raise PlanRuleError(
            "path pattern {template} uses an unknown placeholder".format(template=template)
        )


def source_version(source: dict) -> int:
    version = source.get("schemaVersion")
    if version == 2:
        return 2
    if version == 1:
        return 1
    raise PlanRuleError(
        "unsupported source schemaVersion: " + json.dumps(version)
    )


def artifacts(source: dict) -> List[dict]:
    if source_version(source) == 1:
        return []
    entries = source.get("artifacts") or []
    if not isinstance(entries, list):
        raise PlanRuleError("source artifacts must be a list")
    return entries


def artifact_names(source: dict) -> List[str]:
    return [str(entry.get("name", "")) for entry in artifacts(source)]


def artifacts_by_name(source: dict) -> Dict[str, dict]:
    return {str(entry.get("name", "")): entry for entry in artifacts(source)}


def patterns_for(config: dict, kind: str) -> List[dict]:
    return [pattern for pattern in config["paths"] if pattern["kind"] == kind]


def layer_for_kind(config: dict, kind: str) -> str:
    layers = {pattern["layer"] for pattern in patterns_for(config, kind)}
    if not layers:
        raise PlanRuleError("no layout pattern for artifact kind " + kind)
    if len(layers) > 1:
        raise PlanRuleError(
            "artifact kind {kind} maps to several layers: {layers}".format(
                kind=kind, layers=", ".join(sorted(layers))
            )
        )
    return layers.pop()


def anchors_for(config: dict, layer: str, kind: str, relative: str) -> List[dict]:
    matched = []
    for anchor in config.get("anchors", []):
        if anchor.get("layer") != layer or anchor.get("kind") != kind:
            continue
        suffix = anchor.get("path_suffix")
        if suffix and not relative.endswith(suffix):
            continue
        matched.append(anchor)
    return matched


def coordinates(config: dict, artifact: dict) -> List[dict]:
    entries = []
    seen = set()
    for pattern in patterns_for(config, artifact["kind"]):
        rendered = render(pattern["path"], artifact)
        if rendered not in seen:
            seen.add(rendered)
            entries.append({"path": rendered, "role": "source", "pattern": pattern})
        test_path = pattern.get("test_path")
        if test_path:
            rendered_test = render(test_path, artifact)
            if rendered_test not in seen:
                seen.add(rendered_test)
                entries.append({"path": rendered_test, "role": "test", "pattern": pattern})
    return entries


def classify(root: Path, relative: str) -> str:
    return UPDATE if (Path(root) / relative).exists() else NEW_FILE


def missing_folders(root: Path, paths: Sequence[str]) -> List[str]:
    missing = set()
    for relative in paths:
        folder = Path(relative).parent
        while str(folder) not in ("", "."):
            if (Path(root) / folder).exists():
                break
            missing.add(folder.as_posix())
            folder = folder.parent
    return sorted(missing)


def git_base_commit(root: Path) -> str:
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
        )
    except OSError as error:
        raise PlanRuleError("git is not available on PATH: " + str(error))
    sha = completed.stdout.strip()
    if completed.returncode != 0 or not SHA.match(sha):
        raise PlanRuleError(
            "target is not a git repository with a commit: {root} ({stderr})".format(
                root=root, stderr=completed.stderr.strip() or "no output"
            )
        )
    return sha


def module_file(config: dict) -> str:
    return config.get("verification", {}).get("module_file", "go.mod")


def require_layout(root: Path, config: dict) -> Path:
    resolved = Path(root).expanduser().resolve()
    if not resolved.is_dir():
        raise PlanRuleError("target directory does not exist: " + str(resolved))
    module = resolved / module_file(config)
    if not module.is_file():
        raise PlanRuleError(
            "target is not a governed Go module (missing {module}): {root}".format(
                module=module_file(config), root=resolved
            )
        )
    return resolved


def search(root: Path, relative: str, pattern: str) -> List[Tuple[int, str]]:
    if not pattern.strip():
        raise PlanRuleError("empty search pattern")
    path = Path(root) / relative
    if not path.is_file():
        raise PlanRuleError("cannot search a missing file: " + str(path))
    try:
        completed = subprocess.run(
            ["rg", "-n", "--no-heading", "--color=never", "--fixed-strings", "--", pattern, str(path)],
            capture_output=True,
            text=True,
        )
    except OSError as error:
        raise PlanRuleError("rg is not available on PATH: " + str(error))
    if completed.returncode not in (0, 1):
        raise PlanRuleError(
            "rg failed on {path}: {stderr}".format(
                path=relative, stderr=completed.stderr.strip() or "no output"
            )
        )
    matches = []
    for line in completed.stdout.splitlines():
        if not line.strip():
            continue
        number, _, text = line.partition(":")
        matches.append((int(number), text))
    return matches


def resolve(root: Path, relative: str, pattern: str) -> dict:
    matches = search(root, relative, pattern)
    if len(matches) == 1:
        return {"resolution": UNIQUE, "line_hint": matches[0][0], "matches": 1}
    if len(matches) > 1:
        return {"resolution": AMBIGUOUS, "line_hint": 0, "matches": len(matches)}
    return {"resolution": MISSING, "line_hint": 0, "matches": 0}


def resolve_scope(root: Path, relative: str, scope: str, anchor: str) -> dict:
    scope_matches = search(root, relative, scope)
    anchor_matches = search(root, relative, anchor)
    if len(anchor_matches) == 1 and len(scope_matches) == 1:
        return {"resolution": UNIQUE, "line_hint": anchor_matches[0][0], "matches": 1}
    if not anchor_matches or not scope_matches:
        return {"resolution": MISSING, "line_hint": 0, "matches": len(anchor_matches)}
    return {"resolution": AMBIGUOUS, "line_hint": 0, "matches": len(anchor_matches)}


def phases_of(workflow: dict, phase_type: str) -> List[dict]:
    return [
        phase
        for phase in workflow.get("phases", [])
        if phase.get("phaseType") == phase_type
    ]


def single_phase(workflow: dict, phase_type: str) -> dict:
    phases = phases_of(workflow, phase_type)
    if not phases:
        raise PlanRuleError(
            "workflow {workflow} has no {phase} phase".format(
                workflow=workflow.get("workflowId"), phase=phase_type
            )
        )
    if len(phases) > 1:
        raise PlanRuleError(
            "workflow {workflow} has {count} {phase} phases; the skill cannot pick one".format(
                workflow=workflow.get("workflowId"), count=len(phases), phase=phase_type
            )
        )
    return phases[0]


def require_approved_source(phase: dict) -> dict:
    if phase.get("state") != SOURCE_STATE:
        raise PlanRuleError(
            "{phase} phase {phase_id} is {state}, not {expected}".format(
                phase=phase.get("phaseType"),
                phase_id=phase.get("phaseId"),
                state=phase.get("state"),
                expected=SOURCE_STATE,
            )
        )
    result = phase.get("result")
    if result is None:
        raise PlanRuleError(
            "{phase} phase {phase_id} has no result".format(
                phase=phase.get("phaseType"), phase_id=phase.get("phaseId")
            )
        )
    return result


def deviations(source: dict, plan: dict) -> Dict[str, Tuple[str, str]]:
    changed = {}
    for field in GOVERNED_FIELDS:
        before = canonical(source.get(field))
        after = canonical(plan.get(field))
        if before != after:
            changed[field] = (before, after)
    return changed


def correction_errors(source: dict, plan: dict) -> List[str]:
    corrections = plan.get("corrections") or []
    if not isinstance(corrections, list):
        return ["corrections: must be an array"]

    errors = []
    listed = []
    for position, entry in enumerate(corrections):
        if not isinstance(entry, dict):
            errors.append("corrections[{position}]: must be an object".format(position=position))
            continue
        field = entry.get("field")
        listed.append(field)

    changed = deviations(source, plan)
    for field in sorted(changed):
        if field not in listed:
            errors.append(
                "{field}: differs from the source result without a corrections entry".format(
                    field=field
                )
            )
    for field in listed:
        if field not in GOVERNED_FIELDS:
            errors.append(
                "corrections[{field}]: field is not governed (expected one of {fields})".format(
                    field=field, fields=", ".join(GOVERNED_FIELDS)
                )
            )
        elif field not in changed:
            errors.append(
                "corrections[{field}]: field is listed as corrected but matches the source result".format(
                    field=field
                )
            )
    duplicates = sorted({field for field in listed if listed.count(field) > 1})
    for field in duplicates:
        errors.append("corrections[{field}]: corrected more than once".format(field=field))
    return errors


def relation_errors(source: dict, plan: dict, config: dict) -> Tuple[List[str], List[str]]:
    errors = []
    warnings = []

    team = plan.get("team") or []
    agents = []
    for position, entry in enumerate(team):
        if not isinstance(entry, dict):
            continue
        agents.append(entry.get("agent"))
        if entry.get("agent") != entry.get("layer"):
            errors.append(
                "team[{position}].layer: {layer} does not match agent {agent}".format(
                    position=position, layer=entry.get("layer"), agent=entry.get("agent")
                )
            )
        for skill in entry.get("skills") or []:
            if not (SKILLS_ROOT / str(skill)).is_dir():
                warnings.append(
                    "team[{position}].skills: {skill} is not a skill under src/adapters/skills".format(
                        position=position, skill=skill
                    )
                )

    for position, entry in enumerate(team):
        if not isinstance(entry, dict):
            continue
        for dependency in entry.get("waits_for") or []:
            if dependency not in agents:
                errors.append(
                    "team[{position}].waits_for: {dependency} is not a team agent".format(
                        position=position, dependency=dependency
                    )
                )

    known = set(artifact_names(source))
    for position, step in enumerate(plan.get("steps") or []):
        if not isinstance(step, dict):
            continue
        if step.get("agent") not in agents:
            errors.append(
                "steps[{position}].agent: {agent} is not a team agent".format(
                    position=position, agent=step.get("agent")
                )
            )
        if step.get("artifact") not in known:
            errors.append(
                "steps[{position}].artifact: {artifact} is not in the source artifacts ({known})".format(
                    position=position,
                    artifact=step.get("artifact"),
                    known=", ".join(sorted(known)),
                )
            )

    for position, step in enumerate(plan.get("steps") or []):
        if not isinstance(step, dict):
            continue
        entry = artifacts_by_name(source).get(str(step.get("artifact")))
        if entry is None:
            continue
        try:
            expected = layer_for_kind(config, str(entry.get("kind")))
        except PlanRuleError as error:
            warnings.append("steps[{position}].artifact: {message}".format(position=position, message=error))
            continue
        if step.get("layer") != expected:
            warnings.append(
                "steps[{position}].layer: {layer} does not match the {expected} pattern for {kind}".format(
                    position=position,
                    layer=step.get("layer"),
                    expected=expected,
                    kind=entry.get("kind"),
                )
            )

    return errors, warnings


def filesystem_errors(root: Path, plan: dict) -> Tuple[List[str], List[str]]:
    errors = []
    warnings = []
    root = Path(root)

    for position, step in enumerate(plan.get("steps") or []):
        if not isinstance(step, dict):
            continue
        for entry in step.get("new_files") or []:
            if not isinstance(entry, dict):
                continue
            relative = str(entry.get("path"))
            if (root / relative).exists():
                errors.append(
                    "steps[{position}].new_files: {path} already exists in the target".format(
                        position=position, path=relative
                    )
                )
        for entry in step.get("updates") or []:
            if not isinstance(entry, dict):
                continue
            relative = str(entry.get("path"))
            if not (root / relative).is_file():
                errors.append(
                    "steps[{position}].updates: {path} does not exist in the target".format(
                        position=position, path=relative
                    )
                )
        declared = set(step.get("new_folders") or [])
        for folder in step.get("new_folders") or []:
            parent = Path(str(folder)).parent
            if str(parent) not in ("", ".") and not (root / parent).is_dir() and parent.as_posix() not in declared:
                errors.append(
                    "steps[{position}].new_folders: parent {parent} of {folder} does not exist".format(
                        position=position, parent=parent.as_posix(), folder=folder
                    )
                )
            if (root / str(folder)).is_dir():
                warnings.append(
                    "steps[{position}].new_folders: {folder} already exists".format(
                        position=position, folder=folder
                    )
                )

    return errors, warnings


def anchor_rows(root: Path, plan: dict) -> List[dict]:
    rows = []
    for position, step in enumerate(plan.get("steps") or []):
        if not isinstance(step, dict):
            continue
        for entry in step.get("updates") or []:
            if not isinstance(entry, dict):
                continue
            relative = str(entry.get("path"))
            scope = str(entry.get("scope"))
            anchor = str(entry.get("anchor"))
            resolved = resolve_scope(root, relative, scope, anchor)
            rows.append(
                {
                    "step": step.get("order"),
                    "path": relative,
                    "scope": scope,
                    "op": entry.get("op"),
                    "resolution": resolved["resolution"],
                    "line_hint": resolved["line_hint"],
                    "matches": resolved["matches"],
                    "entry": entry,
                }
            )
    return rows


def refresh_line_hints(plan: dict, rows: Sequence[dict]) -> int:
    refreshed = 0
    for row in rows:
        entry = row["entry"]
        if entry.get("line_hint") != row["line_hint"]:
            refreshed += 1
        entry["line_hint"] = row["line_hint"]
    return refreshed


def team_from_config(config: dict) -> List[dict]:
    team = []
    for layer in config.get("layers", LAYERS):
        entry = config["layer_skills"].get(layer)
        if entry is None:
            continue
        team.append(
            {
                "agent": layer,
                "layer": layer,
                "skills": list(entry["skills"]),
                "waits_for": [dependency for dependency in entry["waits_for"] if dependency in config["layer_skills"]],
            }
        )
    return team


def skill_catalog(config: dict) -> List[str]:
    names = set()
    for entry in config["layer_skills"].values():
        names.update(entry["skills"])
    return sorted(names)
