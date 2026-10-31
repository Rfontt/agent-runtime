"""Shared eval inputs: identifiers, the shipped fixtures and the fixture Go module.

Every rule reads its inputs from here, so a fixture change lands in one file. The module
builder creates the governed project the plan is verified against, including the git
commit the scaffold records as target.baseCommit.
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
from typing import Iterator, List, Optional, Sequence

from plan_rules import FIXTURES_PATH, load_config

WORKFLOW_ID = "11111111-1111-4111-8111-111111111111"
SOURCE_PHASE_ID = "22222222-2222-4222-8222-222222222222"
PLAN_PHASE_ID = "33333333-3333-4333-8333-333333333333"

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"

CONFIG = load_config()

MODULE_FILES = {
    "go.mod": """module example.com/product

go 1.25
""",
    "internal/domain/product/repository.go": """package product

import "context"

type Product struct {
	Name  string
	Price int
}

func (p Product) Rename(name string) (Product, error) {
	p.Name = name
	return p, nil
}

type ProductRepository interface {
	FindByID(ctx context.Context, id string) (Product, error)
}

type MemoryProductRepository struct {
	items map[string]Product
}

func NewMemoryProductRepository() *MemoryProductRepository {
	return &MemoryProductRepository{items: map[string]Product{}}
}
""",
    "internal/adapters/http/router.go": """package http

import "net/http"

type Handler struct {
	created int
}

func (h *Handler) Create(w http.ResponseWriter, r *http.Request) {
	w.WriteHeader(http.StatusCreated)
}

func Register(mux *http.ServeMux, h *Handler) {
	mux.HandleFunc("GET /health", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusOK)
	})
}
""",
    "internal/infra/container.go": """package infra

import "example.com/product/internal/domain/product"

type Container struct {
	Products *product.MemoryProductRepository
}

func NewContainer() *Container {
	container := &Container{Products: product.NewMemoryProductRepository()}
	return container
}
""",
}

DUPLICATE_INTERFACE = """
type ProductRepository interface {
	FindByID(ctx context.Context, id string) (Product, error)
}
"""


def read_fixture(name: str) -> dict:
    return json.loads((FIXTURES_PATH / name).read_text(encoding="utf-8"))


def source_v2() -> dict:
    return read_fixture("source-grill-v2.json")


def source_v1() -> dict:
    return read_fixture("source-grill-v1.json")


def plan_valid() -> dict:
    return read_fixture("plan-valid.json")


def plan_unknown_artifact() -> dict:
    return read_fixture("plan-unknown-artifact.json")


def plan_existing_new_file() -> dict:
    return read_fixture("plan-existing-new-file.json")


def plan_error_catalog_drift() -> dict:
    return read_fixture("plan-error-catalog-drift.json")


def plan_corrected_drift() -> dict:
    return read_fixture("plan-error-catalog-corrected.json")


def write_module(root: Path, duplicate_scope: bool = False) -> Path:
    for relative, content in MODULE_FILES.items():
        path = Path(root) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    if duplicate_scope:
        repository = Path(root) / "internal/domain/product/repository.go"
        repository.write_text(repository.read_text(encoding="utf-8") + DUPLICATE_INTERFACE, encoding="utf-8")
    return Path(root)


def git_commit(root: Path) -> str:
    identity = ["-c", "user.name=plan-eval", "-c", "user.email=plan-eval@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q"], cwd=str(root), check=True, capture_output=True, text=True)
    subprocess.run(
        ["git"] + identity + ["commit", "-q", "--allow-empty", "-m", "fixture"],
        cwd=str(root),
        check=True,
        capture_output=True,
        text=True,
    )
    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(root), check=True, capture_output=True, text=True
    )
    return completed.stdout.strip()


@contextmanager
def fixture_module(duplicate_scope: bool = False) -> Iterator[Path]:
    with tempfile.TemporaryDirectory(prefix="plan-module-") as directory:
        root = write_module(Path(directory), duplicate_scope=duplicate_scope)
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
    rebound["target"] = {
        "root": str(root),
        "baseCommit": base_commit or git_base_commit(root),
    }
    return rebound


def git_base_commit(root: Path) -> str:
    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(root), check=True, capture_output=True, text=True
    )
    return completed.stdout.strip()


def write_plan(plan: dict, directory: Path, name: str = "plan.json") -> Path:
    path = Path(directory) / name
    path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    return path


def run_script(
    name: str,
    args: Sequence[object],
    workspace: Optional[str] = None,
    cwd: Optional[str] = None,
) -> subprocess.CompletedProcess:
    environment = os.environ.copy()
    if workspace is not None:
        environment["AGENT_RUNTIME_WORKSPACE"] = workspace
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / name)] + [str(argument) for argument in args],
        capture_output=True,
        text=True,
        env=environment,
        cwd=cwd or workspace,
    )


def run_validate(
    plan: dict,
    directory: Path,
    source: Optional[dict] = None,
    workspace: Optional[str] = None,
) -> subprocess.CompletedProcess:
    plan_path = write_plan(plan, directory)
    arguments: List[str] = [str(plan_path), plan["phaseId"], plan["workflowId"]]
    if source is not None:
        arguments.extend(["--source", str(write_plan(source, directory, "source.json"))])
    return run_script("validate-plan.py", arguments, workspace=workspace)


def run_verify(plan: dict, directory: Path, workspace: Optional[str] = None) -> subprocess.CompletedProcess:
    return run_script(
        "verify-plan.py", [str(write_plan(plan, directory, "verify-plan.json"))], workspace=workspace
    )
