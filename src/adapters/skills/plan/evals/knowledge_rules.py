"""Knowledge CLI rules: the project map, examples and guideline lookup.

Every rule builds its own governed Go project in a temporary directory and removes
it again, so no fixture module is ever committed.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List, Optional

from .harness import expect

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
LAYERS = ("domain", "application", "adapters")


def _planning() -> dict:
    return {
        "schemaVersion": 1,
        "layers": list(LAYERS),
        "layerKinds": {
            "domain": {"role": "domain", "kinds": ["aggregate", "policy"], "waitsFor": []},
            "application": {"role": "application", "kinds": ["command-handler"], "waitsFor": ["domain"]},
            "adapters": {"role": "adapters", "kinds": ["http-endpoint"], "waitsFor": ["domain"]},
        },
        "kinds": [
            {
                "kind": "aggregate",
                "layer": "domain",
                "files": [
                    {
                        "role": "aggregate",
                        "path": "internal/domain/{slug}/{slug}.go",
                        "testPath": "internal/domain/{slug}/{slug}_test.go",
                    }
                ],
                "guideline": "go/domain/aggregate",
            },
            {
                "kind": "http-endpoint",
                "layer": "adapters",
                "files": [
                    {
                        "role": "handler",
                        "path": "internal/adapters/http/handler/{slug}_http_handler.go",
                        "testPath": "internal/adapters/http/{slug}_http_handler_test.go",
                    },
                    {
                        "role": "request",
                        "path": "internal/adapters/http/request/{slug}_request.go",
                    },
                    {
                        "role": "router",
                        "path": "internal/adapters/http/router.go",
                        "optional": True,
                    },
                ],
                "guideline": "go/adapters/http/http-endpoint",
            },
            {
                "kind": "command-handler",
                "layer": "application",
                "files": [
                    {
                        "role": "command",
                        "path": "internal/application/{slug}/command/{slug}.go",
                        "testPath": "internal/application/{slug}/command/{slug}_test.go",
                    }
                ],
                "guideline": "go/application/command-handler",
            },
            {
                "kind": "policy",
                "layer": "domain",
                "files": [
                    {
                        "role": "policy",
                        "path": "internal/domain/policy/policy.go",
                        "testPath": "internal/domain/policy/policy_test.go",
                    }
                ],
                "guideline": "go/domain/policy",
            },
        ],
        "mirrorSkip": [".git", "node_modules", ".agent-runtime"],
        "verification": {
            "format": ["gofmt", "-w", "."],
            "build": ["go", "build", "./..."],
            "test": ["go", "test", "./..."],
        },
        "limits": {"filesRead": 50, "alternatives": 2},
    }


PRODUCT = '''package product

type Product struct {
\tID          string
\tDescription string
}

func NewProduct(id string, description string) (*Product, error) {
\treturn &Product{ID: id, Description: description}, nil
}
'''

PRODUCT_TEST = '''package product

import "testing"

func TestNewProduct(t *testing.T) {
\tif _, err := NewProduct("1", "one"); err != nil {
\t\tt.Fatal(err)
\t}
}
'''

ORDER = '''package order

type Order struct {
\tID string
}

func NewOrder(id string) (*Order, error) {
\treturn &Order{ID: id}, nil
}
'''

HTTP_HANDLER = '''package handler

type Handler struct{}

func NewHandler() *Handler {
\treturn &Handler{}
}

func (h *Handler) CreateUser() {}
'''

HTTP_REQUEST = '''package request

type CreateUserRequest struct {
\tName string
}
'''

ROUTER = '''package http

type Handler interface {
\tCreateUser()
}

type Router struct{}

func (r *Router) POST(pattern string, handler func()) {}

func Register(router *Router, handler Handler) {
\trouter.POST("/users", handler.CreateUser)
}
'''

GUIDELINES = (
    "go/domain/aggregate",
    "go/adapters/http/http-endpoint",
    "go/application/command-handler",
    "go/domain/policy",
)

EXAMPLES = {
    "go/domain/aggregate": ("aggregate.go",),
    "go/adapters/http/http-endpoint": ("handler.go", "request.go", "router.go"),
    "go/application/command-handler": ("command.go",),
    "go/domain/policy": ("policy.go",),
}


@contextmanager
def project(
    missing_guideline: Optional[str] = None, require_go: bool = False
) -> Iterator[Path]:
    if shutil.which("git") is None:
        raise RuntimeError("git is not on PATH; the knowledge fixture cannot be built")
    if require_go:
        _require_go()
    root = Path(tempfile.mkdtemp(prefix="plan-knowledge-"))
    try:
        _write_project(root, missing_guideline)
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


@contextmanager
def scratch() -> Iterator[Path]:
    root = Path(tempfile.mkdtemp(prefix="plan-knowledge-empty-"))
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _write_project(root: Path, missing_guideline: Optional[str]) -> None:
    _write(root / "internal/domain/product/product.go", PRODUCT)
    _write(root / "internal/domain/product/product_test.go", PRODUCT_TEST)
    _write(root / "internal/domain/order/order.go", ORDER)
    _write(
        root / "internal/adapters/http/handler/create-user_http_handler.go",
        HTTP_HANDLER,
    )
    _write(
        root / "internal/adapters/http/request/create-user_request.go",
        HTTP_REQUEST,
    )
    _write(root / "internal/adapters/http/router.go", ROUTER)
    _write(
        root / ".agent-runtime/planning.json",
        json.dumps(_planning(), indent=2),
    )
    for name in GUIDELINES:
        kind_dir = root / ".agent-runtime" / "guidelines" / name
        if name != missing_guideline:
            _write(kind_dir / "guideline.md", "# " + name.rsplit("/", 1)[-1] + "\n")
        for part in ("template.md", "rules.md", "anti-patterns.md", "test-shape.md"):
            _write(kind_dir / part, "# " + part[:-3] + "\n")
        for example in EXAMPLES[name]:
            _write(kind_dir / "examples" / example, "package example\n")

    if shutil.which("go") is not None:
        _run_command(["go", "mod", "init", "example.com/project"], root)
    else:
        _write(root / "go.mod", "module example.com/project\n\ngo 1.22\n")

    _run_command(["git", "init", "-q"], root)
    _run_command(["git", "add", "-A"], root)
    _run_command(
        [
            "git",
            "-c",
            "user.name=Plan Eval",
            "-c",
            "user.email=eval@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-qm",
            "fixture",
        ],
        root,
    )


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _run_command(args: List[str], cwd: Path) -> None:
    result = subprocess.run(
        args, cwd=str(cwd), capture_output=True, text=True, timeout=90
    )
    if result.returncode != 0:
        raise RuntimeError(
            "{command} failed: {detail}".format(
                command=" ".join(args), detail=(result.stderr or result.stdout).strip()
            )
        )


def _require_go() -> None:
    if shutil.which("go") is None:
        raise RuntimeError(
            "go is not on PATH; the Go-dependent knowledge rule cannot run "
            "(install the Go toolchain or add it to PATH)"
        )


def _run(script: str, *args: str):
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / script), *args],
        capture_output=True,
        text=True,
        timeout=120,
    )


def _json(proc, label: str):
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise AssertionError(
            "{label}: stdout is not JSON (exit {code})\nstdout: {stdout}\nstderr: {stderr}".format(
                label=label,
                code=proc.returncode,
                stdout=proc.stdout[:1000],
                stderr=proc.stderr[:1000],
            )
        )


def _exit_detail(proc) -> str:
    return "exit {code}; stdout: {stdout}; stderr: {stderr}".format(
        code=proc.returncode, stdout=proc.stdout[:800], stderr=proc.stderr[:800]
    )


def idx_01() -> Optional[str]:
    with project(require_go=True) as root:
        proc = _run("index-project.py", "--target", str(root))
        if proc.returncode != 0:
            return "index-project failed: " + _exit_detail(proc)
        document = _json(proc, "index-project")
        packages = {item["name"]: item for item in document.get("packages", [])}
        problems: List[str] = []
        for package_name, type_name, constructor in (
            ("product", "Product", "NewProduct"),
            ("order", "Order", "NewOrder"),
        ):
            package = packages.get(package_name)
            if package is None:
                problems.append("{0} package is absent".format(package_name))
                continue
            type_entry = next(
                (item for item in package["types"] if item["name"] == type_name), None
            )
            if type_entry is None or type_entry["kind"] != "struct":
                problems.append("{0} is not a struct in {1}".format(type_name, package_name))
            signature = next(
                (
                    item["signature"]
                    for item in package["funcs"]
                    if item["name"] == constructor
                ),
                "",
            )
            if not signature.startswith("func {0}(".format(constructor)):
                problems.append("{0} signature is absent".format(constructor))
            if "{" in signature or "return" in signature:
                problems.append("{0} signature contains a body".format(constructor))
        return expect(not problems, "; ".join(problems))


def idx_02() -> Optional[str]:
    with project(require_go=True) as root:
        proc = _run("index-project.py", "--target", str(root))
        if proc.returncode != 0:
            return "index-project failed: " + _exit_detail(proc)
        document = _json(proc, "index-project")
        artifacts = {
            (item["kind"], item["role"]): item
            for item in document.get("artifacts", [])
        }
        declared = {
            (entry["kind"], role["role"]): role
            for entry in _planning()["kinds"]
            for role in entry["files"]
        }
        expected = {
            ("aggregate", "aggregate"): (True, True, False),
            ("http-endpoint", "handler"): (True, False, False),
            ("http-endpoint", "request"): (True, False, False),
            ("http-endpoint", "router"): (True, False, True),
            ("command-handler", "command"): (False, False, False),
            ("policy", "policy"): (False, False, False),
        }
        problems = []
        for key, (exists, test_exists, optional) in expected.items():
            artifact = artifacts.get(key)
            if artifact is None:
                problems.append("{0}/{1} is absent from artifacts".format(*key))
                continue
            if artifact.get("exists") is not exists:
                problems.append(
                    "{0}/{1} exists is {2}".format(
                        key[0], key[1], artifact.get("exists")
                    )
                )
            if artifact.get("testExists") is not test_exists:
                problems.append(
                    "{0}/{1} testExists is {2}".format(
                        key[0], key[1], artifact.get("testExists")
                    )
                )
            if artifact.get("optional") is not optional:
                problems.append(
                    "{0}/{1} optional is {2}".format(
                        key[0], key[1], artifact.get("optional")
                    )
                )
            if artifact.get("path") != declared[key]["path"]:
                problems.append(
                    "{0}/{1} carries path {2}".format(
                        key[0], key[1], artifact.get("path")
                    )
                )
        if any(item.get("kind") == "policy" and item.get("exists") for item in document["artifacts"]):
            problems.append("a planned but absent policy is reported as existing")
        return expect(not problems, "; ".join(problems))


def idx_03() -> Optional[str]:
    with project() as _source, scratch() as target:
        _write(
            target / ".agent-runtime/planning.json",
            json.dumps(_planning(), indent=2),
        )
        proc = _run("index-project.py", "--target", str(target))
        return expect(
            proc.returncode == 2,
            "expected exit 2 on a non-Go target; " + _exit_detail(proc),
        )


def idx_04() -> Optional[str]:
    with scratch() as target:
        _write(target / "go.mod", "module example.com/project\n\ngo 1.22\n")
        _run_command(["git", "init", "-q"], target)
        proc = _run("index-project.py", "--target", str(target))
        return expect(
            proc.returncode == 5,
            "expected exit 5 without planning.json; " + _exit_detail(proc),
        )


def idx_05() -> Optional[str]:
    with project(require_go=True) as root:
        proc = _run("index-project.py", "--target", str(root))
        if proc.returncode != 0:
            return "index-project failed: " + _exit_detail(proc)
        document = _json(proc, "index-project")
        endpoint = next(
            entry for entry in _planning()["kinds"] if entry["kind"] == "http-endpoint"
        )
        declared_roles = [role["role"] for role in endpoint["files"]]
        rows = [
            item
            for item in document.get("artifacts", [])
            if item.get("kind") == "http-endpoint"
        ]
        actual_roles = [item.get("role") for item in rows]
        return expect(
            actual_roles == declared_roles,
            "expected one row per role {0}, got {1}".format(declared_roles, actual_roles),
        )


def ex_01() -> Optional[str]:
    with project() as root:
        proc = _run("find-examples.py", "--target", str(root), "--kind", "http-endpoint")
        if proc.returncode != 0:
            return "find-examples failed: " + _exit_detail(proc)
        results = _json(proc, "find-examples")
        if not isinstance(results, list) or not results:
            return "expected a non-empty result list; got: " + repr(results)[:500]
        matches = [
            item
            for item in results
            if item.get("role") == "router"
            and item.get("path", "").endswith("router.go")
            and '"/users"' in item.get("anchor", "")
            and "router.POST" in item.get("snippet", "")
        ]
        return expect(bool(matches), "route registration site is absent: " + repr(results)[:800])


def ex_02() -> Optional[str]:
    with project() as root:
        proc = _run("find-examples.py", "--target", str(root), "--kind", "not-a-kind")
        return expect(
            proc.returncode == 3,
            "expected exit 3 for an unknown kind; " + _exit_detail(proc),
        )


def ex_03() -> Optional[str]:
    with project() as root:
        proc = _run("find-examples.py", "--target", str(root), "--kind", "policy")
        if proc.returncode != 0:
            return "expected exit 0 for a known kind without instances; " + _exit_detail(proc)
        results = _json(proc, "find-examples")
        return expect(results == [], "expected [], got: " + repr(results)[:500])


def ex_04() -> Optional[str]:
    with project() as root:
        proc = _run(
            "find-examples.py",
            "--target",
            str(root),
            "--kind",
            "http-endpoint",
            "--role",
            "router",
        )
        if proc.returncode != 0:
            return "find-examples --role failed: " + _exit_detail(proc)
        results = _json(proc, "find-examples --role")
        if not isinstance(results, list) or not results:
            return "expected a non-empty router result list; got: " + repr(results)[:500]
        problems = []
        wrong_roles = [item.get("role") for item in results if item.get("role") != "router"]
        if wrong_roles:
            problems.append("non-router roles returned: " + ", ".join(map(str, wrong_roles)))
        wrong_paths = [
            item.get("path")
            for item in results
            if not item.get("path", "").endswith("router.go")
        ]
        if wrong_paths:
            problems.append("non-router paths returned: " + ", ".join(map(str, wrong_paths)))
        return expect(not problems, "; ".join(problems))


def desc_01() -> Optional[str]:
    with project() as root:
        proc = _run("describe-kind.py", "--target", str(root), "--list")
        if proc.returncode != 0:
            return "describe-kind --list failed: " + _exit_detail(proc)
        items = _json(proc, "describe-kind --list")
        if not isinstance(items, list):
            return "expected a JSON array, got: " + repr(items)[:300]
        expected = [entry["kind"] for entry in _planning()["kinds"]]
        problems = []
        if len(items) != len(expected):
            problems.append("expected {0} kinds, got {1}".format(len(expected), len(items)))
        if {item.get("kind") for item in items} != set(expected):
            problems.append("listed kinds differ from planning.json")
        missing = [item.get("kind") for item in items if item.get("provided") is not True]
        if missing:
            problems.append("provided is not true for: " + ", ".join(map(str, missing)))
        return expect(not problems, "; ".join(problems))


def desc_02() -> Optional[str]:
    with project(missing_guideline="go/domain/policy") as root:
        proc = _run("describe-kind.py", "--target", str(root), "--kind", "policy")
        return expect(
            proc.returncode == 4,
            "expected exit 4 for a missing guideline; " + _exit_detail(proc),
        )


def desc_03() -> Optional[str]:
    with project() as root:
        proc = _run(
            "describe-kind.py", "--target", str(root), "--kind", "http-endpoint"
        )
        if proc.returncode != 0:
            return "describe-kind --kind failed: " + _exit_detail(proc)
        document = _json(proc, "describe-kind --kind")
        endpoint = next(
            entry for entry in _planning()["kinds"] if entry["kind"] == "http-endpoint"
        )
        declared = [
            {
                "role": role["role"],
                "path": role["path"],
                "testPath": role.get("testPath", ""),
                "optional": bool(role.get("optional", False)),
            }
            for role in endpoint["files"]
        ]
        files = document.get("files")
        if files != declared:
            return "files is {0}, expected {1}".format(files, declared)
        guideline_files = document.get("guidelineFiles", [])
        if "guideline.md" not in guideline_files:
            return "guidelineFiles does not carry guideline.md: " + repr(guideline_files)
        return None


RULES = (
    (
        "IDX-01",
        "the map lists both aggregates with their constructor signatures",
        idx_01,
    ),
    (
        "IDX-02",
        "the artifacts section reflects what exists on disk, not what is planned",
        idx_02,
    ),
    ("IDX-03", "exit 2 on a non-Go target", idx_03),
    ("IDX-04", "exit 5 when planning.json is missing", idx_04),
    ("IDX-05", "index-project prints one artifact row per role", idx_05),
    (
        "EX-01",
        "find-examples returns the existing route registration site for http-endpoint",
        ex_01,
    ),
    ("EX-02", "unknown kind exits 3", ex_02),
    ("EX-03", "a known kind with no instance exits 0 with []", ex_03),
    (
        "EX-04",
        "find-examples --role router returns only router files",
        ex_04,
    ),
    ("DESC-01", "--list returns every kind with provided: true", desc_01),
    (
        "DESC-02",
        "a kind present in planning.json whose guideline file is absent exits 4",
        desc_02,
    ),
    (
        "DESC-03",
        "describe-kind --kind returns every declared role in files",
        desc_03,
    ),
)
