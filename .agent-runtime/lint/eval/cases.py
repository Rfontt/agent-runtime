"""One violation per rule, and what must catch it.

id, layer that must fail, rule id that must be named, file written, contents.
"""

from __future__ import annotations

PLANNING = {
    "kinds": [
        {"layer": "domain", "files": [{"path": "internal/domain/{slug}/aggregate.go"}]},
        {"layer": "application", "files": [{"path": "internal/application/{slug}/command_handler.go"}]},
        {"layer": "adapters", "files": [{"path": "internal/adapters/http/handler/endpoint.go"}]},
    ]
}

CASES = [
    ("VCONF-DOMAIN-01", "LINT-domain", "DOMAIN-ARCH-01", "internal/domain/account/bad.go",
     'package account\n\nimport _ "net/http"\n'),
    ("VCONF-DOMAIN-02", "LINT-domain", "DOMAIN-ARCH-01", "internal/domain/account/bad.go",
     'package account\n\nimport _ "database/sql"\n'),
    ("VCONF-APPLICATION-01", "LINT-application", "APPLICATION-ARCH-01", "internal/application/account/bad.go",
     'package account\n\nimport _ "database/sql"\n'),
    ("VCONF-ADAPTERS-HTTP-01", "LINT-adapters-http-request", "ADAPTERS-HTTP-CONV-01",
     "internal/adapters/http/request/bad.go",
     'package request\n\nimport _ "example.com/fixture/internal/application/account"\n'),
    ("VCONF-ADAPTERS-HTTP-02", "LINT-adapters-http-response", "ADAPTERS-HTTP-CONV-01",
     "internal/adapters/http/response/bad.go",
     'package response\n\nimport _ "example.com/fixture/internal/domain/account"\n'),
]
