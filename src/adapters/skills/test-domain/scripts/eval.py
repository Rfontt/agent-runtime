"""Final quality gate for Go domain tests written with the test-domain skill."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

RULES = {
    "TST-GEN-01": ("error", "every domain package with production code ships a test file"),
    "TST-GEN-02": ("error", "tests never synchronize with time.Sleep"),
    "TST-GEN-03": ("warning", "tests never use uuid.New() or time.Now() as expected values"),
    "TST-ASR-01": ("error", "no assertion library unless go.mod already depends on one"),
    "TST-ASR-02": ("error", "sentinel errors compared with errors.Is/As, never error strings"),
    "TST-DOM-01": ("error", "domain tests import no infrastructure"),
    "TST-DOM-02": ("error", "domain tests use no test doubles"),
    "TST-DOM-03": ("error", "go test ./internal/domain/... passes"),
    "TST-DOM-04": ("error", "fixtures use fixed UUID constants"),
    "TST-FIX-01": ("warning", "packages with several tests ship a fixture file"),
    "TST-FIX-02": ("error", "fixture builders contain no branching"),
    "TST-LOG-01": ("error", "no switch inside a test body; express cases as a table"),
    "TST-LOG-02": ("error", "no ad-hoc loop over data in a test; iterate a table with t.Run"),
    "TST-LOG-03": ("error", "the expected value is never derived from got, result, or response"),
}

KINDS = ["aggregate", "value-object", "entity", "domain-service", "policy", "all"]

INFRA_IMPORTS = [
    "database/sql",
    "net/http",
    "gorm.io",
    "github.com/gin-gonic",
    "github.com/lib/pq",
    "github.com/mattn/go-sqlite3",
    "github.com/go-sql-driver/mysql",
    "github.com/jmoiron/sqlx",
    "github.com/go-resty/resty",
]

FIXTURE_SUFFIX = "_test_fixtures_test.go"


def read(path):
    return path.read_text(encoding="utf-8", errors="replace")


def rg_matches(patterns, path, fixed=False):
    if isinstance(patterns, str):
        patterns = [patterns]
    args = ["rg", "--with-filename", "--line-number", "--no-heading", "--color", "never"]
    if fixed:
        args.append("-F")
    for pattern in patterns:
        args.extend(["-e", pattern])
    args.append(str(path))
    completed = subprocess.run(args, capture_output=True, text=True)
    if completed.returncode not in (0, 1):
        raise RuntimeError(f"rg failed: {completed.stderr.strip()}")
    hits = []
    for line in completed.stdout.splitlines():
        location, _, rest = line.partition(":")
        number, _, text = rest.partition(":")
        hits.append((location, int(number or 0), text))
    return hits


def rg_count(pattern, path):
    completed = subprocess.run(
        ["rg", "--with-filename", "--count", "--no-heading", "-e", pattern, str(path)],
        capture_output=True,
        text=True,
    )
    if completed.returncode not in (0, 1):
        raise RuntimeError(f"rg failed: {completed.stderr.strip()}")
    total = 0
    for line in completed.stdout.splitlines():
        _, _, count = line.rpartition(":")
        total += int(count or 0)
    return total


def rg_files(pattern, directory):
    completed = subprocess.run(
        ["rg", "--files-with-matches", "--no-heading", "-e", pattern, str(directory)],
        capture_output=True,
        text=True,
    )
    if completed.returncode not in (0, 1):
        raise RuntimeError(f"rg failed: {completed.stderr.strip()}")
    return [Path(line) for line in completed.stdout.splitlines() if line]


def go_files(directory, test):
    suffix = "_test.go" if test else ".go"
    return sorted(
        path
        for path in directory.rglob("*" + suffix)
        if test or not path.name.endswith("_test.go")
    )


def result(rule_id, passed, message, evidence=None, severity=None):
    return {
        "id": rule_id,
        "status": "pass" if passed else "fail",
        "severity": severity or RULES[rule_id][0],
        "message": message,
        "evidence": evidence,
    }


def scan(files, rule_id, pass_message, fail_message, patterns, fixed=False, severity=None):
    hits = []
    for path in files:
        for location, number, _text in rg_matches(patterns, path, fixed=fixed):
            hits.append(f"{location}:{number}")
    return [
        result(
            rule_id,
            not hits,
            pass_message if not hits else fail_message,
            ", ".join(hits[:8]) if hits else None,
            severity=severity,
        )
    ]


def function_name(text):
    rest = text.split("func ", 1)[1].strip() if "func " in text else ""
    if not rest or rest.startswith("("):
        return ""
    return rest.split("(", 1)[0].strip()


def is_builder(name):
    if not name:
        return False
    for prefix in ("an", "a"):
        if name.startswith(prefix) and len(name) > len(prefix) and name[len(prefix)].isupper():
            return True
    return False


def builder_branch_names(path):
    functions = [
        (number, function_name(text)) for _location, number, text in rg_matches(r"^func ", path)
    ]
    names = []
    for _location, number, _text in rg_matches(r"^\s+(?:if|for|switch)\s", path):
        owners = [name for start, name in functions if start < number]
        if owners and is_builder(owners[-1]):
            names.append(owners[-1])
    return sorted(set(names))


ALLOWED_LOOP_TARGETS = (
    "tests",
    "testCases",
    "testcases",
    "cases",
    "table",
    "tt.",
    "tc.",
    "[]any{",
    "[]struct{",
    "[]string{",
    "[]int{",
)


def allowed_loop(text):
    line = text.strip()
    if line.startswith("for b.Loop()"):
        return True
    if "range b.N" in line:
        return True
    if not line.startswith("for "):
        return False
    _head, _, tail = line.partition("range ")
    if not tail:
        return False
    if tail.strip().rstrip("{").strip().isdigit():
        return True
    return tail.strip().startswith(ALLOWED_LOOP_TARGETS)


def check_test_logic(files):
    switch_hits = []
    loop_hits = []
    for path in files:
        for location, number, _text in rg_matches(r"^\s*switch\s", path):
            switch_hits.append(f"{location}:{number}")
        for location, number, text in rg_matches(r"^\s*for\s", path):
            if not allowed_loop(text):
                loop_hits.append(f"{location}:{number} ({text.strip()[:48]})")
    return [
        result(
            "TST-LOG-01",
            not switch_hits,
            "no switch in tests" if not switch_hits else "switch in a test body; express the cases as a table",
            ", ".join(switch_hits[:8]) if switch_hits else None,
        ),
        result(
            "TST-LOG-02",
            not loop_hits,
            "no ad-hoc loops in tests" if not loop_hits else "loop over data in a test; use a table with t.Run",
            ", ".join(loop_hits[:8]) if loop_hits else None,
        ),
    ]


def check_expected_derivation(files):
    hits = []
    patterns = [
        r"(?:want|expected)\s*:?=\s*.*\b(?:got|result|response)\.",
        r"\b(?:want|expected)\.\w+\s*=\s*.*\b(?:got|result|response)\.",
    ]
    for path in files:
        for pattern in patterns:
            for location, number, _text in rg_matches(pattern, path):
                hits.append(f"{location}:{number}")
    return [
        result(
            "TST-LOG-03",
            not hits,
            "expected values are independent from the result"
            if not hits
            else "expected value derived from got/result; hardcode it or use a fixture",
            ", ".join(hits[:8]) if hits else None,
        )
    ]


def check_packages_have_tests(domain):
    results = []
    for package in sorted({path.parent for path in go_files(domain, test=False)}):
        tests = list(package.glob("*_test.go"))
        results.append(
            result(
                "TST-GEN-01",
                bool(tests),
                f"{package.name} has a test file" if tests else f"{package.name} has no test file",
                None if tests else str(package),
            )
        )
    return results


def check_no_sleep(files):
    return scan(
        files,
        "TST-GEN-02",
        "no time.Sleep in tests",
        "time.Sleep found in a test; wait on a channel or a fake clock",
        r"time\.Sleep\(",
    )


def check_no_random_expected(files):
    return scan(
        files,
        "TST-GEN-03",
        "expected values are hardcoded",
        "uuid.New() or time.Now() used as a test value; use a fixed constant",
        [r"uuid\.New\(\)", r"time\.Now\(\)"],
        severity="warning",
    )


def check_no_assert_library(root, files):
    dependency_file = root / "go.mod"
    declared = read(dependency_file) if dependency_file.exists() else ""
    optional = "testify" in declared or "gotest.tools" in declared
    hits = []
    for path in files:
        for location, number, _text in rg_matches(r"\b(?:assert|require)\.[A-Z]", path):
            hits.append(f"{location}:{number}")
    passed = not hits or optional
    message = "no assertion library used"
    if hits and optional:
        message = "assertion library used and declared in go.mod"
    if hits and not optional:
        message = "assertion library used without being declared in go.mod"
    return [result("TST-ASR-01", passed, message, ", ".join(hits[:8]) if hits else None)]


def check_error_semantics(files):
    return scan(
        files,
        "TST-ASR-02",
        "errors compared with errors.Is/As",
        "error compared through its message; use errors.Is or errors.As",
        [
            r"err\.Error\(\)\s*==",
            r"==\s*err\.Error\(\)",
            r"strings\.Contains\(err\.Error\(\)",
        ],
    )


def check_no_infra_imports(files):
    hits = []
    for path in files:
        for forbidden in INFRA_IMPORTS:
            found = rg_matches(forbidden, path, fixed=True)
            for location, number, _text in found:
                hits.append(f"{location}:{number} ({forbidden})")
                break
    return [
        result(
            "TST-DOM-01",
            not hits,
            "domain tests import no infrastructure" if not hits else "infrastructure imported in a domain test",
            ", ".join(hits[:8]) if hits else None,
        )
    ]


def check_no_doubles(files):
    return scan(
        files,
        "TST-DOM-02",
        "domain tests use no test doubles",
        "test double found in a domain test",
        r"(?:type\s+(?:mock|fake|stub|spy)|NewMock|go\.uber\.org/mock|testify/mock)",
    )


def check_fixture_uuid(files):
    fixtures = [path for path in files if path.name.endswith(FIXTURE_SUFFIX)]
    if not fixtures:
        return [result("TST-DOM-04", True, "no fixture file to check", severity="warning")]
    return scan(
        fixtures,
        "TST-DOM-04",
        "fixtures use fixed UUID constants",
        "fixture generates a random UUID; use a fixed constant",
        r"uuid\.New\(\)",
    )


def check_fixture_file_present(domain):
    results = []
    for package in sorted({path.parent for path in go_files(domain, test=True)}):
        test_count = sum(rg_count(r"^func Test", path) for path in package.glob("*_test.go"))
        has_fixture = bool(list(package.glob("*" + FIXTURE_SUFFIX)))
        results.append(
            result(
                "TST-FIX-01",
                test_count < 2 or has_fixture,
                "fixture file present"
                if has_fixture
                else ("fewer than 2 tests, fixture not required" if test_count < 2 else f"{test_count} tests without a fixture file"),
                None if has_fixture or test_count < 2 else str(package),
                severity=RULES["TST-FIX-01"][0],
            )
        )
    return results


def check_fixture_no_branching(files):
    hits = []
    for path in files:
        if not path.name.endswith(FIXTURE_SUFFIX):
            continue
        names = builder_branch_names(path)
        if names:
            hits.append(f"{path} ({', '.join(names)})")
    return [
        result(
            "TST-FIX-02",
            not hits,
            "fixture builders contain no branching" if not hits else "fixture builder branches; split it into one builder per state",
            ", ".join(hits[:8]) if hits else None,
        )
    ]


def check_go_test(root):
    try:
        completed = subprocess.run(
            ["go", "test", "./internal/domain/...", "-count=1"],
            cwd=str(root),
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return [result("TST-DOM-03", False, "go toolchain not found", None)]
    output = (completed.stdout + completed.stderr).strip()
    return [
        result(
            "TST-DOM-03",
            completed.returncode == 0,
            "go test passed" if completed.returncode == 0 else "go test failed",
            output[-600:] if output else None,
        )
    ]


def main():
    parser = argparse.ArgumentParser(description="Evaluate Go domain tests")
    parser.add_argument("--target-dir")
    parser.add_argument("--kind", default="all", choices=KINDS)
    parser.add_argument("--skip", action="append", default=[])
    parser.add_argument("--explain", action="store_true")
    args = parser.parse_args()

    if args.explain:
        for rule_id, (severity, rationale) in RULES.items():
            print(f"{rule_id} [{severity}] {rationale}")
        return

    if not args.target_dir:
        parser.error("--target-dir is required")

    if shutil.which("rg") is None:
        print(json.dumps({"results": [
            {
                "id": "TST-PRE-02",
                "status": "fail",
                "severity": "error",
                "message": "ripgrep (rg) not found on PATH; install it and re-run",
                "evidence": None,
            }
        ], "passed": 0, "failed": 1, "total": 1}, indent=2))
        sys.exit(1)

    root = Path(args.target_dir).resolve()
    domain = root / "internal" / "domain"

    if not domain.is_dir():
        print(json.dumps({"results": [
            {
                "id": "TST-PRE-01",
                "status": "fail",
                "severity": "error",
                "message": f"internal/domain not found under {root}",
                "evidence": str(root),
            }
        ], "passed": 0, "failed": 1, "total": 1}, indent=2))
        sys.exit(1)

    files = go_files(domain, test=True)

    results = []
    results.extend(check_packages_have_tests(domain))
    results.extend(check_no_sleep(files))
    results.extend(check_no_random_expected(files))
    results.extend(check_no_assert_library(root, files))
    results.extend(check_error_semantics(files))
    results.extend(check_no_infra_imports(files))
    results.extend(check_no_doubles(files))
    results.extend(check_fixture_uuid(files))
    results.extend(check_fixture_file_present(domain))
    results.extend(check_fixture_no_branching(files))
    results.extend(check_go_test(root))

    results.extend(check_test_logic(files))
    results.extend(check_expected_derivation(files))
    if args.skip:
        results = [r for r in results if r["id"] not in args.skip]

    failures = [r for r in results if r["status"] == "fail" and r["severity"] == "error"]
    print(json.dumps({
        "results": results,
        "passed": len([r for r in results if r["status"] == "pass"]),
        "failed": len(failures),
        "total": len(results),
    }, indent=2))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
