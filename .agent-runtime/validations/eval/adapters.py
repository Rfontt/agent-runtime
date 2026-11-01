from __future__ import annotations

from cases import assert_rejection


_HANDLER = """package handler

type OrderHTTPHandler struct{}
"""

_REQUEST = """package request

type CreateOrderRequest struct {
\tID string `json:\"id\"`
}
"""

_RESPONSE = """package response

type CreateOrderResponse struct {
\tID string `json:\"id\"`
}
"""


def _http_structure_accepts():
    return assert_rejection(
        "ADAPTERS-HTTP-STRUCT-01",
        {
            "internal/adapters/http/handler/order_http_handler.go": _HANDLER,
            "internal/adapters/http/request/create_order_request.go": _REQUEST,
            "internal/adapters/http/response/create_order_response.go": _RESPONSE,
        },
        {
            "internal/adapters/http/handler/order_http_handler.go": _HANDLER + "\n" + _REQUEST,
            "internal/adapters/http/request/create_order_request.go": _REQUEST,
            "internal/adapters/http/response/create_order_response.go": _RESPONSE,
        },
    )
RULES = (
    ("VCONF-ADAPTERS-01", "a DTO declared in the HTTP handler file is rejected", _http_structure_accepts),
)
