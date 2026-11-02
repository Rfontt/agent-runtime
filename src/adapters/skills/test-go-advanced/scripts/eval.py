"""Final quality gate for Go fuzz targets, benchmarks, examples, and coverage."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RULES = {
    "TST-ADV-01": ("error", "every fuzz target seeds its corpus with f.Add"),
    "TST-ADV-02": ("warning", "benchmarks use b.Loop instead of the b.N loop"),
    "TST-ADV-03": ("warning", "examples declare an output comment"),
    "TST-ADV-04": ("error", "go vet ./... passes"),
    "TST-ADV-05": ("error", "go test -count=1 ./... passes"),
    "TST-ADV-06": ("warning", "coverage stays above the threshold"),
    "TST-LOG-01": ("error", "no switch inside a test body; express cases as a table"),
    "TST-LOG-02": ("error", "no ad-hoc loop over data in a test; iterate a table with t.Run"),
    "TST-LOG-03": ("error", "the expected value is never derived from got, result, or response"),
}

CHECKS = ["fuzz", "bench", "examples", "run", "coverage", "all"]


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


def test_files(root):
    return sorted(
        path
        for path in root.rglob("*_test.go")
        if "vendor" not in path.parts and ".git" not in path.parts
    )


def function_bodies(path):
    lines = read(path).splitlines()
    starts = []
    for _location, number, text in rg_matches(r"^func ", path):
        name = function_name(text)
        if name:
            starts.append((number, name))
    bodies = {}
    for index, (number, name) in enumerate(starts):
        end = starts[index + 1][0] - 1 if index + 1 < len(starts) else len(lines)
        bodies[name] = "\n".join(lines[number - 1:end])
    return bodies


def check_fuzz(files):
    found = 0
    hits = []
    for path in files:
        for name, body in function_bodies(path).items():
            if not name.startswith("Fuzz"):
                continue
            found += 1
            if "f.Add(" not in body:
                hits.append(f"{path} ({name} has no f.Add)")
    return [
        result(
            "TST-ADV-01",
            not hits,
            f"{found} fuzz targets seed their corpus" if found and not hits else ("no fuzz target found" if not found else "fuzz target without seeds"),
            ", ".join(hits[:8]) if hits else None,
            severity=RULES["TST-ADV-01"][0] if found else "warning",
        )
    ]


def check_bench(files):
    found = 0
    hits = []
    for path in files:
        for name, body in function_bodies(path).items():
            if not name.startswith("Benchmark"):
                continue
            found += 1
            if "b.Loop()" not in body and "b.N" in body and "b.ResetTimer()" not in body:
                hits.append(f"{path} ({name} uses b.N without b.ResetTimer)")
    return [
        result(
            "TST-ADV-02",
            not hits,
            f"{found} benchmarks use b.Loop" if found and not hits else ("no benchmark found" if not found else "benchmark uses the legacy loop"),
            ", ".join(hits[:8]) if hits else None,
            severity="warning",
        )
    ]


def check_examples(files):
    found = 0
    hits = []
    for path in files:
        for name, body in function_bodies(path).items():
            if not name.startswith("Example"):
                continue
            found += 1
            if "// Output:" not in body and "// Unordered output:" not in body:
                hits.append(f"{path} ({name} has no output comment)")
    return [
        result(
            "TST-ADV-03",
            not hits,
            f"{found} examples declare output" if found and not hits else ("no example found" if not found else "example without an output comment"),
            ", ".join(hits[:8]) if hits else None,
            severity="warning",
        )
    ]


def run_go(root, args):
    try:
        return subprocess.run(args, cwd=str(root), capture_output=True, text=True)
    except FileNotFoundError:
        return None


def check_vet(root):
    completed = run_go(root, ["go", "vet", "./..."])
    if completed is None:
        return [result("TST-ADV-04", False, "go toolchain not found", None)]
    output = (completed.stdout + completed.stderr).strip()
    return [
        result(
            "TST-ADV-04",
            completed.returncode == 0,
            "go vet passed" if completed.returncode == 0 else "go vet failed",
            output[-600:] if output else None,
        )
    ]


def check_run(root):
    completed = run_go(root, ["go", "test", "-count=1", "./..."])
    if completed is None:
        return [result("TST-ADV-05", False, "go toolchain not found", None)]
    output = (completed.stdout + completed.stderr).strip()
    return [
        result(
            "TST-ADV-05",
            completed.returncode == 0,
            "go test passed" if completed.returncode == 0 else "go test failed",
            output[-800:] if output else None,
        )
    ]


def check_coverage(root, minimum):
    with tempfile.NamedTemporaryFile(suffix=".out", delete=False) as handle:
        profile = Path(handle.name)
    try:
        completed = run_go(root, ["go", "test", "-count=1", "-coverprofile=" + str(profile), "./..."])
        if completed is None:
            return [result("TST-ADV-06", False, "go toolchain not found", None, severity="warning")]
        summary = run_go(root, ["go", "tool", "cover", "-func=" + str(profile)])
        if summary is None or summary.returncode != 0:
            return [result("TST-ADV-06", False, "coverage report could not be generated", None, severity="warning")]
        total_lines = [line for line in summary.stdout.splitlines() if line.strip().endswith("%")]
        total_line = total_lines[-1] if total_lines else ""
        total = float(total_line.split()[-1].rstrip("%")) if total_line else 0.0
        return [
            result(
                "TST-ADV-06",
                total >= minimum,
                f"total coverage {total:.1f}%" if total >= minimum else f"total coverage {total:.1f}% below {minimum:.1f}%",
                total_line or None,
                severity="warning",
            )
        ]
    finally:
        profile.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Evaluate advanced Go testing concerns")
    parser.add_argument("--target-dir")
    parser.add_argument("--check", default="all", choices=CHECKS)
    parser.add_argument("--min-coverage", type=float, default=70.0)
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
    if not (root / "go.mod").exists():
        print(json.dumps({"results": [
            {
                "id": "TST-PRE-01",
                "status": "fail",
                "severity": "error",
                "message": f"go.mod not found under {root}",
                "evidence": str(root),
            }
        ], "passed": 0, "failed": 1, "total": 1}, indent=2))
        sys.exit(1)

    files = test_files(root)

    results = []
    if args.check in ("fuzz", "all"):
        results.extend(check_fuzz(files))
    if args.check in ("bench", "all"):
        results.extend(check_bench(files))
    if args.check in ("examples", "all"):
        results.extend(check_examples(files))
    if args.check in ("run", "all"):
        results.extend(check_vet(root))
        results.extend(check_run(root))
    if args.check in ("coverage", "all"):
        results.extend(check_coverage(root, args.min_coverage))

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
