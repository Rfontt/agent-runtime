"""Error type carrying the stage exit code."""

from __future__ import annotations


class DispatchError(Exception):
    """Raised when dispatch cannot prepare or complete the stage."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
