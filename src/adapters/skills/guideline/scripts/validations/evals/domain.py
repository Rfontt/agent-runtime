from __future__ import annotations

from .cases import assert_rejection


_GOOD_AGGREGATE = """package order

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

_GOOD_EXCEPTIONS = """package order

type OrderAlreadyExistsError struct{}

func (e *OrderAlreadyExistsError) Error() string {
\treturn \"order already exists\"
}
"""

_GOOD_REPOSITORY = """package order

import \"context\"

type OrderRepository interface {
\tAdd(ctx context.Context, order *Order) error
}
"""


def _domain_structure_accepts():
    return assert_rejection(
        "DOMAIN-STRUCT-01",
        {
            "internal/domain/order/order.go": _GOOD_AGGREGATE,
            "internal/domain/order/order_exceptions.go": _GOOD_EXCEPTIONS,
            "internal/domain/order/order_repository.go": _GOOD_REPOSITORY,
        },
        {
            "internal/domain/order/order.go": _GOOD_AGGREGATE + "\n" + _GOOD_REPOSITORY.split("\n", 2)[2],
            "internal/domain/order/order_exceptions.go": _GOOD_EXCEPTIONS,
            "internal/domain/order/order_repository.go": "package order\n",
        },
    )


def _domain_design_accepts():
    broken = """package order

type Order struct {
\tID string
}

func NewOrder(id string) (*Order, error) {
\treturn &Order{ID: id}, nil
}
"""
    return assert_rejection(
        "DOMAIN-DESIGN-01",
        {"internal/domain/order/order.go": _GOOD_AGGREGATE},
        {"internal/domain/order/order.go": broken},
    )


RULES = (
    ("VCONF-DOMAIN-01", "a repository port declared in the aggregate file is rejected", _domain_structure_accepts),
    ("VCONF-DOMAIN-02", "an aggregate without validation is rejected", _domain_design_accepts),
)
