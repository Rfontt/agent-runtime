"""What each layer may import, and where it is judged.

This is the only file that states a policy; `template.py` renders it and `generate.py` writes it out.
"""

from __future__ import annotations

from typing import Dict, List

BOUNDARIES: Dict[str, List[tuple]] = {
    "domain": [
        ("internal/application", "DOMAIN-ARCH-01: the domain must not import the application layer"),
        ("internal/adapters", "DOMAIN-ARCH-01: the domain must not import an adapter"),
        ("net/http", "DOMAIN-ARCH-01: the domain must not depend on HTTP"),
        ("database/sql", "DOMAIN-ARCH-01: the domain must not depend on the database"),
        ("github.com/gin-gonic/gin", "DOMAIN-ARCH-01: the domain must not depend on the HTTP framework"),
    ],
    "application": [
        ("internal/adapters", "APPLICATION-ARCH-01: the application must not import an adapter"),
        ("net/http", "APPLICATION-ARCH-01: the application must not depend on HTTP"),
        ("database/sql", "APPLICATION-ARCH-01: the application must not depend on the database"),
        ("github.com/gin-gonic/gin", "APPLICATION-ARCH-01: the application must not depend on the framework"),
    ],
    # A request DTO carries primitives only; a response DTO may take the use case result, which is the
    # project's own convention (response.NewCreateAccountResponse(result)), but never a domain type.
    "adapters-http-request": [
        ("internal/domain", "ADAPTERS-HTTP-CONV-01: a request DTO carries primitives, never a domain type"),
        ("internal/application", "ADAPTERS-HTTP-CONV-01: a request DTO carries primitives, never an application type"),
    ],
    "adapters-http-response": [
        ("internal/domain", "ADAPTERS-HTTP-CONV-01: a response DTO must not carry a domain type"),
    ],
}

# The packages each config is run on. The rule inside applies to every file of that run: depguard
# resolves its `files` globs against the config directory (.agent-runtime/lint), so a path glob is a
# trap — the scoping is the package list.
SCOPE = {
    "domain": {"run": ["./internal/domain/..."]},
    "application": {"run": ["./internal/application/..."]},
    "adapters-http-request": {"run": ["./internal/adapters/http/request/..."]},
    "adapters-http-response": {"run": ["./internal/adapters/http/response/..."]},
}

# planning.json names the layer; a layer may own more than one config.
CONFIGS = {
    "domain": ["domain"],
    "application": ["application"],
    "adapters": ["adapters-http-request", "adapters-http-response"],
}

STDLIB = ("net/http", "database/sql", "github.com")


def package_for(module: str, suffix: str) -> str:
    return suffix if suffix.startswith(STDLIB) else f"{module}/{suffix}"
