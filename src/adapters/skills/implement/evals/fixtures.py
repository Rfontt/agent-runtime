"""Shared eval inputs: identifiers, the shipped fixtures, the fixture Go module and runners.

Every rule reads its inputs from here, so a fixture change lands in one file. The module
builder creates the governed project the plan is executed against, including the git
commit the plan records as target.baseCommit.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Sequence

from implement_rules import FIXTURES_PATH

WORKFLOW_ID = "11111111-1111-4111-8111-111111111111"
SOURCE_PHASE_ID = "22222222-2222-4222-8222-222222222222"
PLAN_PHASE_ID = "33333333-3333-4333-8333-333333333333"
IMPLEMENT_PHASE_ID = "44444444-4444-4444-8444-444444444444"

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"

IDENTITY = [
    "-c",
    "user.name=implement-eval",
    "-c",
    "user.email=implement-eval@example.com",
    "-c",
    "commit.gpgsign=false",
]

MODULE_FILES = {
    "go.mod": "module example.com/product\n\ngo 1.25\n",
    "internal/domain/product/repository.go": """package product

import "context"

type Product struct {
\tName  string
\tPrice int
}

func (p Product) Rename(name string) (Product, error) {
\tp.Name = name
\treturn p, nil
}

type ProductRepository interface {
\tFindByID(ctx context.Context, id string) (Product, error)
}

type MemoryProductRepository struct {
\titems map[string]Product
}

func NewMemoryProductRepository() *MemoryProductRepository {
\treturn &MemoryProductRepository{items: map[string]Product{}}
}
""",
    "internal/adapters/http/router.go": """package http

import "net/http"

type Handler struct {
\tcreated int
}

func (h *Handler) Create(w http.ResponseWriter, r *http.Request) {
\tw.WriteHeader(http.StatusCreated)
}

func Register(mux *http.ServeMux, h *Handler) {
\tmux.HandleFunc("GET /health", func(w http.ResponseWriter, r *http.Request) {
\t\tw.WriteHeader(http.StatusOK)
\t})
}
""",
    "internal/infra/container.go": """package infra

import "example.com/product/internal/domain/product"

type Container struct {
\tProducts *product.MemoryProductRepository
}

func NewContainer() *Container {
\tcontainer := &Container{Products: product.NewMemoryProductRepository()}
\treturn container
}
""",
}

DUPLICATE_INTERFACE = """
type ProductRepository interface {
\tFindByID(ctx context.Context, id string) (Product, error)
}
"""

RENAMED_INTERFACE = "type RepositoryPort interface"


def read_fixture(name: str) -> dict:
    return json.loads((FIXTURES_PATH / name).read_text(encoding="utf-8"))


def plan_approved() -> dict:
    return read_fixture("plan-approved.json")


def implement_result() -> dict:
    return read_fixture("implement-result-v1.json")


def write_module(root: Path, variant: str = "default") -> Path:
    files = dict(MODULE_FILES)
    repository = files["internal/domain/product/repository.go"]
    if variant == "duplicate":
        files["internal/domain/product/repository.go"] = repository + DUPLICATE_INTERFACE
    if variant == "renamed":
        files["internal/domain/product/repository.go"] = repository.replace(
            "type ProductRepository interface", RENAMED_INTERFACE
        )
    for relative, content in files.items():
        path = Path(root) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return Path(root)


def git_commit(root: Path, message: str = "fixture") -> str:
    inside = subprocess.run(
        ["git", "rev-parse", "--git-dir"], cwd=str(root), capture_output=True, text=True
    )
    if inside.returncode != 0:
        subprocess.run(["git", "init", "-q"], cwd=str(root), check=True, capture_output=True, text=True)
    subprocess.run(
        ["git"] + IDENTITY + ["commit", "-q", "--allow-empty", "-m", message],
        cwd=str(root),
        check=True,
        capture_output=True,
        text=True,
    )
    return git_head(root)


def git_head(root: Path) -> str:
    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(root), check=True, capture_output=True, text=True
    )
    return completed.stdout.strip()


@contextmanager
def fixture_module(variant: str = "default") -> Iterator[Path]:
    with tempfile.TemporaryDirectory(prefix="implement-module-") as directory:
        root = write_module(Path(directory), variant=variant)
        git_commit(root)
        yield root


def rebind(
    plan: dict,
    root: Path,
    workflow_id: str = WORKFLOW_ID,
    phase_id: str = PLAN_PHASE_ID,
    source_phase_id: str = SOURCE_PHASE_ID,
    base_commit: Optional[str] = None,
) -> dict:
    rebound = copy.deepcopy(plan)
    rebound["workflowId"] = workflow_id
    rebound["phaseId"] = phase_id
    rebound["sourcePhaseId"] = source_phase_id
    rebound["target"] = {"root": str(root), "baseCommit": base_commit or git_head(root)}
    return rebound


def write_plan(plan: dict, directory: Path, name: str = "plan.json") -> Path:
    path = Path(directory) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    return path


def run_script(name: str, args: Sequence[object], workspace: Optional[str] = None) -> subprocess.CompletedProcess:
    environment = os.environ.copy()
    if workspace is not None:
        environment["AGENT_RUNTIME_WORKSPACE"] = workspace
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / name)] + [str(argument) for argument in args],
        capture_output=True,
        text=True,
        env=environment,
        cwd=workspace,
    )


def run_resolve(plan_path: Path, *extra: str) -> subprocess.CompletedProcess:
    return run_script("resolve-anchors.py", [str(plan_path)] + list(extra))


def run_schedule(plan_path: Path) -> subprocess.CompletedProcess:
    return run_script("run-step.py", [str(plan_path), "--schedule"])


def run_step(plan_path: Path, order: int) -> subprocess.CompletedProcess:
    return run_script("run-step.py", [str(plan_path), order])
