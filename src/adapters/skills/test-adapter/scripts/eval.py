"""Final quality gate for Go adapter tests written with the test-adapter skill."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

RULES = {
    "TST-GEN-01": ("error", "every adapter package with production code ships a test file"),
    "TST-GEN-02": ("error", "tests never synchronize with time.Sleep"),
    "TST-ASR-01": ("error", "no assertion library unless go.mod already depends on one"),
    "TST-ASR-02": ("error", "sentinel errors compared with errors.Is/As, never error strings"),
    "TST-ADP-01": ("error", "tests use t.TempDir() or testdata, never a hardcoded path"),
    "TST-ADP-02": ("error", "handler tests use httptest.NewRecorder, never a live listener"),
    "TST-ADP-03": ("error", "Gin packages set gin.TestMode in TestMain"),
    "TST-ADP-04": ("error", "go test -race ./internal/adapters/... passes"),
    "TST-ADP-05": ("error", "never deep-compare the *http.Response from Result()"),
    "TST-FIX-01": ("warning", "packages with several tests ship a fixture file"),
    "TST-FIX-02": ("error", "fixture builders contain no branching"),
    "TST-LOG-01": ("error", "no switch inside a test body; express cases as a table"),
    "TST-LOG-02": ("error", "no ad-hoc loop over data in a test; iterate a table with t.Run"),
    "TST-LOG-03": ("error", "the expected value is never derived from got, result, or response"),
}

KINDS = ["file", "sql", "http", "mcp", "consumer", "client", "all"]

FIXTURE_SUFFIX = "_test_fixtures_test.go"

LAYER_DIR = Path("internal") / "adapters"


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


def check_packages_have_tests(layer):
    results = []
    packages = sorted({path.parent for path in go_files(layer, test=False)})
    for package in packages:
        tests = list(package.glob("*_test.go"))
        results.append(
            result(
                "TST-GEN-01",
                bool(tests),
                f"{package.name} has a test file" if tests else f"{package.name} has no test file",
                None if tests else str(package),
            )
        )
    if not results:
        results.append(result("TST-GEN-01", True, "no adapter package to check", severity="warning"))
    return results


def check_no_sleep(files):
    return scan(
        files,
        "TST-GEN-02",
        "no time.Sleep in tests",
        "time.Sleep found in a test; use t.Cleanup, a channel, or a fake clock",
        r"time\.Sleep\(",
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


def check_paths(files):
    hits = []
    for path in files:
        for location, number, _text in rg_matches(
            r'"(?:/Users/|/home/|/tmp/|[A-Za-z]:\\)', path
        ):
            hits.append(f"{location}:{number} (absolute path)")
            break
        writes = rg_matches(r"os\.(?:WriteFile|MkdirAll|Create)\(", path)
        if writes and not rg_matches(r"t\.TempDir\(\)", path):
            hits.append(f"{path}:{writes[0][1]} (writes without t.TempDir())")
    return [
        result(
            "TST-ADP-01",
            not hits,
            "tests use t.TempDir() or testdata" if not hits else "test writes to a path it does not own",
            ", ".join(hits[:8]) if hits else None,
        )
    ]


def check_no_live_listener(files):
    return scan(
        files,
        "TST-ADP-02",
        "handler tests use httptest.NewRecorder",
        "live listener found in a test; use httptest.NewRecorder or httptest.NewServer",
        [r"net\.Listen\(", r"http\.ListenAndServe\("],
    )


def check_gin_test_mode(files):
    gin_files = [path for path in files if rg_matches("gin-gonic/gin", path, fixed=True)]
    if not gin_files:
        return [result("TST-ADP-03", True, "no Gin package to check")]
    hits = []
    for package in sorted({path.parent for path in gin_files}):
        package_files = list(package.glob("*_test.go"))
        has_test_main = any(rg_matches(r"func TestMain\(", path) for path in package_files)
        has_test_mode = any(rg_matches(r"gin\.TestMode", path) for path in package_files)
        if not has_test_main or not has_test_mode:
            hits.append(f"{package} (gin.TestMode missing from TestMain)" if has_test_main else f"{package} (no TestMain with gin.TestMode)")
    return [
        result(
            "TST-ADP-03",
            not hits,
            "Gin packages set gin.TestMode in TestMain" if not hits else "gin.TestMode missing from TestMain",
            ", ".join(hits[:8]) if hits else None,
        )
    ]


def check_response_deep_compare(files):
    return scan(
        files,
        "TST-ADP-05",
        "responses are decoded before comparison",
        "the *http.Response from Result() is deep-compared; decode the body and compare the DTO",
        r"(?:DeepEqual|Diff)\([^)]*\.Result\(\)",
    )


def check_fixture_file_present(layer):
    results = []
    for package in sorted({path.parent for path in go_files(layer, test=True)}):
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
                severity="warning",
            )
        )
    if not results:
        results.append(result("TST-FIX-01", True, "no test package to check", severity="warning"))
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
            "fixture builders contain no branching" if not hits else "fixture builder branches; split it into one builder per shape",
            ", ".join(hits[:8]) if hits else None,
        )
    ]


def check_go_test(root):
    try:
        completed = subprocess.run(
            ["go", "test", "-race", "-count=1", "./internal/adapters/..."],
            cwd=str(root),
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return [result("TST-ADP-04", False, "go toolchain not found", None)]
    output = (completed.stdout + completed.stderr).strip()
    return [
        result(
            "TST-ADP-04",
            completed.returncode == 0,
            "go test -race passed" if completed.returncode == 0 else "go test -race failed",
            output[-800:] if output else None,
        )
    ]


def main():
    parser = argparse.ArgumentParser(description="Evaluate Go adapter tests")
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
    layer = root / LAYER_DIR

    if not layer.is_dir():
        print(json.dumps({"results": [
            {
                "id": "TST-PRE-01",
                "status": "fail",
                "severity": "error",
                "message": f"internal/adapters not found under {root}",
                "evidence": str(root),
            }
        ], "passed": 0, "failed": 1, "total": 1}, indent=2))
        sys.exit(1)

    files = go_files(layer, test=True)

    results = []
    results.extend(check_packages_have_tests(layer))
    results.extend(check_no_sleep(files))
    results.extend(check_no_assert_library(root, files))
    results.extend(check_error_semantics(files))
    results.extend(check_paths(files))
    results.extend(check_no_live_listener(files))
    results.extend(check_gin_test_mode(files))
    results.extend(check_response_deep_compare(files))
    results.extend(check_fixture_file_present(layer))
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
