"""Update router.go to add a new route using Go AST helper."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-dir", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--method", required=True)
    parser.add_argument("--route", required=True)
    args = parser.parse_args()

    router_path = Path(args.target_dir) / "internal" / "adapters" / "http" / "router.go"
    if not router_path.exists():
        print(f"ERROR: router.go not found at {router_path}", file=sys.stderr)
        sys.exit(1)

    patch_dir = Path(__file__).resolve().parent / "router_patch"
    binary = patch_dir / "router_patch"

    build = subprocess.run(
        ["go", "build", "-o", str(binary), "./..."],
        capture_output=True, text=True, cwd=str(patch_dir)
    )
    if build.returncode != 0:
        print(f"ERROR: failed to build router_patch: {build.stderr}", file=sys.stderr)
        sys.exit(1)

    result = subprocess.run(
        [str(binary), str(router_path), args.name, args.action, args.method.upper(), args.route],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f"ERROR: router patch failed: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    print(json.dumps({"status": "ok", "message": result.stdout.strip()}))
    sys.exit(0)


if __name__ == "__main__":
    main()