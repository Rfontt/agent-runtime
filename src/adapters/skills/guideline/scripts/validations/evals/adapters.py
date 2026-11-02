from __future__ import annotations

from .cases import assert_rejection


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
_ORDER = """package order

type Order struct {
\tID string
}

func NewOrder(id string) (*Order, error) {
\treturn &Order{ID: id}, nil
}

func (o *Order) validateFields() error {
\treturn nil
}
"""

_USE_CASE_HANDLER = """package handler

import (
\t\"context\"
)

type CreateOrderUseCase interface {
\tHandle(ctx context.Context) error
}

type OrderHTTPHandler struct {
\tcreateOrder CreateOrderUseCase
}

func (h *OrderHTTPHandler) Create() {
\t_ = h.createOrder.Handle(nil)
}
"""

_AGGREGATE_IN_HANDLER = """package handler

import (
\t\"context\"

\t\"example.test/project/internal/domain/order\"
)

type CreateOrderUseCase interface {
\tHandle(ctx context.Context) error
}

type OrderHTTPHandler struct {
\tcreateOrder CreateOrderUseCase
}

func (h *OrderHTTPHandler) Create() {
\t_, _ = order.NewOrder(\"id\")
}
"""


def _http_design_accepts():
    base = {
        "internal/domain/order/order.go": _ORDER,
        "internal/adapters/http/request/create_order_request.go": _REQUEST,
        "internal/adapters/http/response/create_order_response.go": _RESPONSE,
    }
    return assert_rejection(
        "ADAPTERS-HTTP-DESIGN-02",
        {**base, "internal/adapters/http/handler/order_http_handler.go": _USE_CASE_HANDLER},
        {**base, "internal/adapters/http/handler/order_http_handler.go": _AGGREGATE_IN_HANDLER},
    )


RULES = (
    ("VCONF-ADAPTERS-01", "a DTO declared in the HTTP handler file is rejected", _http_structure_accepts),
    ("VCONF-ADAPTERS-02", "an HTTP handler constructing an aggregate is rejected", _http_design_accepts),
)
