from __future__ import annotations

import posixpath

from .... import support


def _exists(relative_path: str) -> bool:
    return (support.target() / relative_path).is_file()


def _evaluate():
    for path, captures in support.instances("http-endpoint", "handler"):
        request_path = support.planned_path("http-endpoint", "request", captures)
        response_path = support.planned_path("http-endpoint", "response", captures)
        if not _exists(request_path):
            return f"{path}: request DTO file is missing at {request_path}"
        if not _exists(response_path):
            return f"{path}: response DTO file is missing at {response_path}"
        for package_file in support.package_files(posixpath.dirname(path)):
            text = support.read(package_file)
            dtos = [
                name for name in support.declared_types(text)
                if name.endswith(("Request", "Response"))
            ]
            if dtos:
                return f"{package_file}: handler directory declares DTO {dtos[0]}"
    return None


RULES = ((
    "ADAPTERS-HTTP-STRUCT-01",
    "RULE-HTTP-ENDPOINT-01, RULE-HTTP-ENDPOINT-05, RULE-HTTP-ENDPOINT-06",
    "handler, request DTO and response DTO live in their planned directories",
    _evaluate,
),)
