"""Fail closed until the lane wave lands.

The IMPLEMENTING action is `lanes`: one worktree, branch and pane per `team[]` member.
That wave is not built yet, so this entrypoint exists only to end the run cleanly with
the gate/state exit code instead of a missing-file traceback.
"""

from __future__ import annotations

import sys


def main() -> int:
    print(
        "lanes: not implemented yet — the lane wave (worktree, branch and pane per layer) ships next. "
        "The run ends here: do not implement the plan by hand.",
        file=sys.stderr,
    )
    return 3


if __name__ == "__main__":
    sys.exit(main())
