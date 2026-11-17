"""Git state helpers shared by the orchestration scripts."""

from __future__ import annotations

import subprocess
from typing import List


class GitError(Exception):
    """Raised when git cannot read the repository state."""


def ensure_repository(root: str) -> None:
    """Raise GitError unless root is inside a git repository."""
    _git(root, ["rev-parse", "--git-dir"])


def head(root: str) -> str:
    """Return the repository HEAD commit."""
    return _git(root, ["rev-parse", "HEAD"]).stdout.strip()


def status(root: str) -> List[str]:
    """Return sorted porcelain status lines."""
    output = _git(root, ["status", "--porcelain"]).stdout
    return sorted(line for line in output.splitlines() if line)


def untracked(root: str, path: str) -> List[str]:
    """Return the individual untracked paths under path."""
    output = _git(root, ["ls-files", "--others", "--exclude-standard", "--", path]).stdout
    return [line for line in output.splitlines() if line]


def _git(root: str, args: List[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            ["git", "-C", root] + args,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except OSError as error:
        raise GitError(str(error))
    except subprocess.CalledProcessError as error:
        message = error.stderr.strip() if error.stderr else str(error)
        raise GitError(message)
