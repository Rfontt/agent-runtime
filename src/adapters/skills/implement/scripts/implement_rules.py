"""Deterministic implement rules: the plan contract, the schedule, templates and anchors.

Every script of this skill reads its schedule, templates and verification commands from
references/implement.json through this module, so implementation behaviour changes in one
file and no script owns a rule. Nothing here decides what to build: the plan is the
contract, and these rules only say when an agent runs, which template creates a file and
whether an anchor still resolves.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from uuid import UUID

import apply_ops

SKILL_ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = SKILL_ROOT / "references" / "implement.json"
SCHEMA_PATH = SKILL_ROOT / "references" / "implement-result-v1.schema.json"
FIXTURES_PATH = SKILL_ROOT / "references" / "fixtures"
PLAN_SKILL = SKILLS_ROOT / "plan"

PLANNING = "PLANNING"
IMPLEMENTING = "IMPLEMENTING"
APPROVED = "APPROVED"

UNIQUE = "unique"
AMBIGUOUS = "ambiguous"
MISSING = "missing"

APPLIED = "applied"
FAILED = "failed"
PASSED = "passed"

SHA = re.compile(r"^[0-9a-f]{7,40}$")
PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")
IDENTIFIER = re.compile(r"^[A-Za-z_]\w*$")
DATE_TIME = re.compile(
    r"^\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(\.\d+)?([Zz]|[+-]\d{2}:\d{2})$"
)

TYPE_CHECKS = {
    "object": lambda value: isinstance(value, dict),
    "array": lambda value: isinstance(value, list),
    "string": lambda value: isinstance(value, str),
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
    "number": lambda value: isinstance(value, (int, float)) and not isinstance(value, bool),
    "boolean": lambda value: isinstance(value, bool),
}


class ImplementRuleError(Exception):
    """Raised when an input violates an implement rule; the message carries the code."""


def fail(code: str, detail: str) -> ImplementRuleError:
    return ImplementRuleError("{code}: {detail}".format(code=code, detail=detail))


def load_config(path: Optional[Path] = None) -> dict:
    return json.loads(Path(path or CONFIG_PATH).read_text(encoding="utf-8"))


def load_plan(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_schema(path: Optional[Path] = None) -> dict:
    return json.loads(Path(path or SCHEMA_PATH).read_text(encoding="utf-8"))


def snake_case(name: str) -> str:
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name)
    spaced = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", "_", spaced)
    return spaced.replace("-", "_").replace(" ", "_").lower()


def pascal_case(name: str) -> str:
    return "".join(part[:1].upper() + part[1:] for part in re.split(r"[_\-.\s]+", name) if part)


def safe_relative(value) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    if value.startswith("/") or ".." in Path(value).parts:
        return False
    return True


def plan_problems(plan) -> List[str]:
    """The implement-side contract of a plan result, checked before anything is edited."""
    problems: List[str] = []
    if not isinstance(plan, dict):
        return ["root: the plan result must be an object"]

    if plan.get("schemaVersion") != 1:
        problems.append("schemaVersion: expected 1, got " + json.dumps(plan.get("schemaVersion")))
    for field in ("workflowId", "phaseId", "sourcePhaseId", "createdAt"):
        value = plan.get(field)
        if not isinstance(value, str) or not value.strip():
            problems.append(field + ": must be a non-empty string")
    isolation = plan.get("isolation")
    if not isinstance(isolation, str) or not isolation.strip():
        problems.append("isolation: must be a non-empty string")

    target = plan.get("target")
    if not isinstance(target, dict):
        problems.append("target: must be an object")
    else:
        root = target.get("root")
        if not isinstance(root, str) or not root.startswith("/"):
            problems.append("target.root: must be an absolute path")
        base = target.get("baseCommit")
        if not isinstance(base, str) or SHA.match(base) is None:
            problems.append("target.baseCommit: must be a git sha")

    team = plan.get("team")
    agents: List[str] = []
    if not isinstance(team, list) or not team:
        problems.append("team: must be a non-empty array")
        team = []
    for position, entry in enumerate(team):
        where = "team[{position}]".format(position=position)
        if not isinstance(entry, dict):
            problems.append(where + ": must be an object")
            continue
        for field in ("agent", "layer"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                problems.append(where + "." + field + ": must be a non-empty string")
        if isinstance(entry.get("agent"), str) and entry["agent"].strip():
            if entry["agent"] in agents:
                problems.append(where + ".agent: {agent} appears twice".format(agent=entry["agent"]))
            agents.append(entry["agent"])
        if not isinstance(entry.get("skills"), list):
            problems.append(where + ".skills: must be an array")
        if not isinstance(entry.get("waits_for"), list):
            problems.append(where + ".waits_for: must be an array")

    steps = plan.get("steps")
    if not isinstance(steps, list) or not steps:
        problems.append("steps: the plan must carry at least one step")
        steps = []

    orders = set()
    for position, step in enumerate(steps):
        where = "steps[{position}]".format(position=position)
        if not isinstance(step, dict):
            problems.append(where + ": must be an object")
            continue
        order = step.get("order")
        if not isinstance(order, int) or isinstance(order, bool) or order < 1:
            problems.append(where + ".order: must be a positive integer")
        elif order in orders:
            problems.append(where + ".order: {order} appears twice".format(order=order))
        else:
            orders.add(order)
        for field in ("layer", "agent", "artifact", "goal"):
            if not isinstance(step.get(field), str) or not step[field].strip():
                problems.append(where + "." + field + ": must be a non-empty string")
        if isinstance(step.get("agent"), str) and step["agent"] not in agents:
            problems.append(where + ".agent: {agent} is not a team agent".format(agent=step["agent"]))
        folders = step.get("new_folders")
        if not isinstance(folders, list):
            problems.append(where + ".new_folders: must be an array")
        else:
            for index, folder in enumerate(folders):
                if not safe_relative(folder):
                    problems.append(
                        "{where}.new_folders[{index}]: must be a relative path".format(where=where, index=index)
                    )
        files = step.get("new_files")
        if not isinstance(files, list):
            problems.append(where + ".new_files: must be an array")
        else:
            for index, entry in enumerate(files):
                problems.extend(
                    _new_file_problems(entry, where + ".new_files[{index}]".format(index=index))
                )
        updates = step.get("updates")
        if not isinstance(updates, list):
            problems.append(where + ".updates: must be an array")
        else:
            for index, entry in enumerate(updates):
                problems.extend(
                    _update_problems(entry, where + ".updates[{index}]".format(index=index))
                )
        acceptance = step.get("acceptance")
        if not isinstance(acceptance, list) or not acceptance:
            problems.append(where + ".acceptance: the step must carry at least one command")
        else:
            for index, command in enumerate(acceptance):
                if not isinstance(command, str) or not command.strip():
                    problems.append(
                        "{where}.acceptance[{index}]: must be a non-empty command".format(
                            where=where, index=index
                        )
                    )

    return problems


def _new_file_problems(entry, where: str) -> List[str]:
    if not isinstance(entry, dict):
        return [where + ": must be an object"]
    problems = []
    if not safe_relative(entry.get("path")):
        problems.append(where + ".path: must be a relative path")
    for field in ("kind", "purpose"):
        if not isinstance(entry.get(field), str) or not entry[field].strip():
            problems.append(where + "." + field + ": must be a non-empty string")
    return problems


def _update_problems(entry, where: str) -> List[str]:
    if not isinstance(entry, dict):
        return [where + ": must be an object"]
    problems = []
    if not safe_relative(entry.get("path")):
        problems.append(where + ".path: must be a relative path")
    for field in ("scope", "anchor"):
        if not isinstance(entry.get(field), str) or not entry[field].strip():
            problems.append(where + "." + field + ": must be a non-empty string")
    hint = entry.get("line_hint")
    if not isinstance(hint, int) or isinstance(hint, bool) or hint < 0:
        problems.append(where + ".line_hint: must be a non-negative integer")
    if entry.get("op") not in apply_ops.OPS:
        problems.append(
            "{where}.op: {op} is not in the edit-ops vocabulary".format(where=where, op=entry.get("op"))
        )
    if not isinstance(entry.get("payload"), dict):
        problems.append(where + ".payload: must be an object")
    return problems


def team_agents(team: Sequence[dict]) -> List[str]:
    return [str(entry.get("agent")) for entry in team if isinstance(entry, dict)]


def schedule(team: Sequence[dict]) -> List[dict]:
    """Wave per dependency level: an empty waits_for runs at once, the rest after."""
    agents = team_agents(team)
    waits: Dict[str, List[str]] = {}
    for entry in team:
        if not isinstance(entry, dict):
            continue
        agent = str(entry.get("agent"))
        dependencies = [str(value) for value in entry.get("waits_for") or []]
        for dependency in dependencies:
            if dependency not in agents:
                raise fail(
                    "SCHEDULE_UNKNOWN_DEPENDENCY",
                    "{agent} waits for {dependency}, which is not in the team".format(
                        agent=agent, dependency=dependency
                    ),
                )
        waits[agent] = dependencies

    waves: List[dict] = []
    completed = set()
    pending = list(agents)
    while pending:
        wave = [agent for agent in pending if set(waits.get(agent, [])) <= completed]
        if not wave:
            raise fail("SCHEDULE_CYCLE", ", ".join(pending) + " can never start")
        waves.append({"wave": len(waves) + 1, "agents": wave})
        completed.update(wave)
        pending = [agent for agent in pending if agent not in completed]
    return waves


def catalog_warnings(team: Sequence[dict], skills_root: Optional[Path] = None) -> List[str]:
    root = Path(skills_root or SKILLS_ROOT)
    warnings = []
    for entry in team:
        if not isinstance(entry, dict):
            continue
        for skill in entry.get("skills") or []:
            if not (root / str(skill)).is_dir():
                warnings.append(
                    "skill: team[{agent}].skills: {skill} is not a skill under src/adapters/skills".format(
                        agent=entry.get("agent"), skill=skill
                    )
                )
    return warnings


def steps_by_agent(plan: dict) -> Dict[str, List[int]]:
    grouped: Dict[str, List[int]] = {}
    for step in plan.get("steps") or []:
        grouped.setdefault(str(step.get("agent")), []).append(int(step.get("order")))
    return {agent: sorted(orders) for agent, orders in grouped.items()}


def schedule_lines(plan: dict) -> List[str]:
    team = plan.get("team") or []
    steps = plan.get("steps") or []
    waves = schedule(team)
    grounded = steps_by_agent(plan)
    lines = [
        "schedule: {agents} agents, {waves} waves, {steps} steps".format(
            agents=len(team), waves=len(waves), steps=len(steps)
        )
    ]
    for wave in waves:
        for agent in wave["agents"]:
            entry = next(entry for entry in team if entry.get("agent") == agent)
            waits = [str(value) for value in entry.get("waits_for") or []]
            lines.append(
                "wave {wave} | {agent} | waits_for: {waits} | mode: {mode} | steps: {steps}".format(
                    wave=wave["wave"],
                    agent=agent,
                    waits=", ".join(waits) if waits else "none",
                    mode="parallel" if not waits else "sequential",
                    steps=", ".join(str(order) for order in grounded.get(agent, [])) or "none",
                )
            )
    return lines


def template_paths(config: dict) -> Dict[str, Path]:
    return {
        str(kind): (SKILL_ROOT / str(relative))
        for kind, relative in (config.get("templates") or {}).items()
    }


def template_for(config: dict, kind: str) -> Path:
    paths = template_paths(config)
    path = paths.get(kind)
    if path is None:
        raise fail(
            "TEMPLATE_MISSING",
            "no template is configured for kind {kind} in references/implement.json".format(kind=kind),
        )
    if not path.is_file():
        raise fail(
            "TEMPLATE_MISSING",
            "template {path} for kind {kind} does not exist".format(path=path, kind=kind),
        )
    return path


def render_template(text: str, values: Dict[str, str]) -> str:
    def replace(match: "re.Match") -> str:
        key = match.group(1)
        if key not in values:
            raise fail("TEMPLATE_PLACEHOLDER", "{" + key + "} is not a template placeholder")
        return values[key]

    return PLACEHOLDER.sub(replace, text)


def package_name(relative: str) -> str:
    parts = Path(relative).parts
    candidate = parts[-2] if len(parts) >= 2 else Path(relative).stem
    cleaned = re.sub(r"[^0-9a-zA-Z_]", "_", candidate.replace("-", "_").lower())
    if not cleaned or cleaned[0].isdigit():
        cleaned = "pkg" + cleaned
    return cleaned


def template_values(relative: str, step: dict, entry: dict) -> Dict[str, str]:
    artifact = str(step.get("artifact") or Path(relative).stem)
    return {
        "package": package_name(relative),
        "layer": str(step.get("layer") or ""),
        "artifact": artifact,
        "name": artifact,
        "name_snake": snake_case(artifact),
        "name_pascal": pascal_case(artifact),
        "purpose": str(entry.get("purpose") or ""),
        "file": str(relative),
    }


def verify_commands(config: dict, layer: str) -> List[List[str]]:
    verify = config.get("verify") or {}
    commands = (verify.get("commands") or {}).get(layer)
    if not commands:
        raise fail(
            "VERIFY_MISSING",
            "no verification command is configured for layer " + str(layer),
        )
    return [[str(part) for part in command] for command in commands]


def module_file(config: dict) -> str:
    return (config.get("verify") or {}).get("module_file", "go.mod")


def target_root(plan: dict, config: dict) -> Path:
    root = Path(str((plan.get("target") or {}).get("root") or "")).expanduser()
    resolved = root.resolve()
    if not resolved.is_dir():
        raise fail("TARGET_MISSING", "target directory does not exist: " + str(resolved))
    module = resolved / module_file(config)
    if not module.is_file():
        raise fail(
            "TARGET_NOT_A_MODULE",
            "target is not a governed Go module (missing {module}): {root}".format(
                module=module_file(config), root=resolved
            ),
        )
    return resolved


def git_head(root: Path) -> str:
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
        )
    except OSError as error:
        raise fail("GIT_UNAVAILABLE", "git is not available on PATH: " + str(error))
    sha = completed.stdout.strip()
    if completed.returncode != 0 or SHA.match(sha) is None:
        raise fail(
            "TARGET_NOT_A_REPOSITORY",
            "target is not a git repository with a commit: {root} ({detail})".format(
                root=root, detail=completed.stderr.strip() or "no output"
            ),
        )
    return sha


def search(root: Path, relative: str, pattern: str) -> List[Tuple[int, str]]:
    if not pattern.strip():
        raise fail("EMPTY_ANCHOR", "empty search pattern for " + relative)
    path = Path(root) / relative
    if not path.is_file():
        raise fail("FILE_MISSING", "cannot search a missing file: " + str(path))
    try:
        completed = subprocess.run(
            ["rg", "-n", "--no-heading", "--color=never", "--fixed-strings", "--", pattern, str(path)],
            capture_output=True,
            text=True,
        )
    except OSError as error:
        raise fail("RG_UNAVAILABLE", "rg is not available on PATH: " + str(error))
    if completed.returncode not in (0, 1):
        raise fail(
            "RG_FAILED",
            "rg failed on {path}: {detail}".format(
                path=relative, detail=completed.stderr.strip() or "no output"
            ),
        )
    matches = []
    for line in completed.stdout.splitlines():
        if not line.strip():
            continue
        number, _, text = line.partition(":")
        matches.append((int(number), text))
    return matches


def resolve_scope(root: Path, relative: str, scope: str, anchor: str) -> dict:
    scope_matches = search(root, relative, scope)
    anchor_matches = search(root, relative, anchor)
    if len(anchor_matches) == 1 and len(scope_matches) == 1:
        return {
            "resolution": UNIQUE,
            "line_hint": anchor_matches[0][0],
            "matches": 1,
            "detail": "line {line}".format(line=anchor_matches[0][0]),
        }
    if not anchor_matches:
        return {
            "resolution": MISSING,
            "line_hint": 0,
            "matches": 0,
            "detail": "anchor matched no location",
        }
    if not scope_matches:
        return {
            "resolution": MISSING,
            "line_hint": 0,
            "matches": len(anchor_matches),
            "detail": "scope {scope!r} matched no location".format(scope=scope),
        }
    if len(anchor_matches) > 1:
        return {
            "resolution": AMBIGUOUS,
            "line_hint": 0,
            "matches": len(anchor_matches),
            "detail": "anchor matched {count} locations".format(count=len(anchor_matches)),
        }
    return {
        "resolution": AMBIGUOUS,
        "line_hint": 0,
        "matches": len(scope_matches),
        "detail": "scope matched {count} locations".format(count=len(scope_matches)),
    }


def update_rows(root: Path, plan: dict) -> List[dict]:
    rows = []
    for step in plan.get("steps") or []:
        if not isinstance(step, dict):
            continue
        for entry in step.get("updates") or []:
            if not isinstance(entry, dict):
                continue
            relative = str(entry.get("path"))
            resolved = resolve_scope(
                root, relative, str(entry.get("scope")), str(entry.get("anchor"))
            )
            rows.append(
                {
                    "step": step.get("order"),
                    "path": relative,
                    "scope": str(entry.get("scope")),
                    "anchor": str(entry.get("anchor")),
                    "op": entry.get("op"),
                    "resolution": resolved["resolution"],
                    "line_hint": resolved["line_hint"],
                    "matches": resolved["matches"],
                    "detail": resolved["detail"],
                }
            )
    return rows


def anchor_line(row: dict) -> str:
    return "step {step} | {path} | {op} | {resolution} | {detail}".format(
        step=row["step"],
        path=row["path"],
        op=row["op"],
        resolution=row["resolution"],
        detail=row["detail"],
    )


def step_by_order(plan: dict, order: int) -> dict:
    for step in plan.get("steps") or []:
        if isinstance(step, dict) and step.get("order") == order:
            return step
    raise fail("STEP_MISSING", "the plan has no step with order " + str(order))


def validate_result(result, schema: Optional[dict] = None) -> List[str]:
    return validate(result, schema or load_schema(), "root")


def validate(instance, schema: dict, path: str) -> List[str]:
    errors: List[str] = []

    if "const" in schema and instance != schema["const"]:
        return [
            _problem(
                path,
                "expected {expected}, got {actual}".format(
                    expected=json.dumps(schema["const"]), actual=json.dumps(instance, default=str)
                ),
            )
        ]

    if "enum" in schema and instance not in schema["enum"]:
        return [
            _problem(
                path,
                "{actual} not in {allowed}".format(
                    actual=json.dumps(instance, default=str), allowed=json.dumps(schema["enum"])
                ),
            )
        ]

    declared = schema.get("type")
    if declared is not None:
        types = declared if isinstance(declared, list) else [declared]
        if not any(TYPE_CHECKS[name](instance) for name in types):
            return [
                _problem(
                    path,
                    "expected {expected} type, got {actual}".format(
                        expected="/".join(types), actual=type(instance).__name__
                    ),
                )
            ]

    if isinstance(instance, dict):
        errors.extend(_validate_object(instance, schema, path))
    elif isinstance(instance, list):
        errors.extend(_validate_array(instance, schema, path))
    elif isinstance(instance, str):
        errors.extend(_validate_string(instance, schema, path))
    elif isinstance(instance, (int, float)) and not isinstance(instance, bool):
        errors.extend(_validate_number(instance, schema, path))

    return errors


def _validate_object(instance: dict, schema: dict, path: str) -> List[str]:
    errors: List[str] = []

    for field in schema.get("required", []):
        if field not in instance:
            errors.append(_problem(path, "missing required field " + field))

    properties = schema.get("properties", {})
    if schema.get("additionalProperties") is False:
        for field in instance:
            if field not in properties:
                errors.append(_problem(path, "unknown field " + field))

    for field, field_schema in properties.items():
        if field in instance:
            errors.extend(validate(instance[field], field_schema, path + "." + field))

    return errors


def _validate_array(instance: list, schema: dict, path: str) -> List[str]:
    errors: List[str] = []

    minimum = schema.get("minItems")
    if minimum is not None and len(instance) < minimum:
        errors.append(
            _problem(path, "array has {size} items, min {minimum}".format(size=len(instance), minimum=minimum))
        )

    maximum = schema.get("maxItems")
    if maximum is not None and len(instance) > maximum:
        errors.append(
            _problem(path, "array has {size} items, max {maximum}".format(size=len(instance), maximum=maximum))
        )

    item_schema = schema.get("items")
    if item_schema is not None:
        for position, item in enumerate(instance):
            errors.extend(
                validate(item, item_schema, "{path}[{position}]".format(path=path, position=position))
            )

    return errors


def _validate_string(instance: str, schema: dict, path: str) -> List[str]:
    errors: List[str] = []

    min_length = schema.get("minLength")
    if min_length is not None and len(instance) < min_length:
        errors.append(_problem(path, "string shorter than {minimum}".format(minimum=min_length)))

    pattern = schema.get("pattern")
    if pattern is not None and re.search(pattern, instance) is None:
        errors.append(_problem(path, "does not match pattern " + pattern))

    if schema.get("format") == "uuid":
        try:
            UUID(instance)
        except ValueError:
            errors.append(_problem(path, "invalid uuid: " + instance))

    if schema.get("format") == "date-time" and DATE_TIME.match(instance) is None:
        errors.append(_problem(path, "invalid date-time: " + instance))

    return errors


def _validate_number(instance, schema: dict, path: str) -> List[str]:
    errors: List[str] = []

    minimum = schema.get("minimum")
    if minimum is not None and instance < minimum:
        errors.append(_problem(path, "{actual} < minimum {minimum}".format(actual=instance, minimum=minimum)))

    maximum = schema.get("maximum")
    if maximum is not None and instance > maximum:
        errors.append(_problem(path, "{actual} > maximum {maximum}".format(actual=instance, maximum=maximum)))

    return errors


def _problem(path: str, message: str) -> str:
    return "{path}: {message}".format(path=path, message=message)


def empty_draft(plan: dict) -> dict:
    return {
        "schemaVersion": 1,
        "workflowId": str(plan.get("workflowId")),
        "sourcePhaseId": str(plan.get("phaseId")),
        "steps": [],
        "summary": summary_of([]),
    }


def summary_of(steps: Sequence[dict]) -> dict:
    return {
        "steps": len(steps),
        "applied": len([step for step in steps if step.get("status") == APPLIED]),
        "failed": len([step for step in steps if step.get("status") == FAILED]),
    }


def record_step(draft: dict, entry: dict) -> dict:
    steps = [step for step in draft.get("steps") or [] if step.get("order") != entry.get("order")]
    steps.append(entry)
    steps.sort(key=lambda step: step.get("order"))
    draft["steps"] = steps
    draft["summary"] = summary_of(steps)
    return draft


def failed_steps(draft: dict) -> List[dict]:
    return [step for step in draft.get("steps") or [] if step.get("status") != APPLIED]
