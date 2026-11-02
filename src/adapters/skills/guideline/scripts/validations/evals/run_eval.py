from __future__ import annotations

from .. import harness
from . import adapters, application, domain


def main() -> None:
    rules = []
    for layer in (domain, application, adapters):
        rules.extend(layer.RULES)
    harness.run(rules)


if __name__ == "__main__":
    main()
