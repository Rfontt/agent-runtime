from __future__ import annotations

from cases import assert_rejection


_COMMAND = """package command

type CreateOrderCommand struct {
\tID string
}
"""

_HANDLER = """package command

type CreateOrderCommandHandler struct{}

func (h *CreateOrderCommandHandler) Handle() {}
"""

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


def _application_structure_accepts_embedded_command():
    return assert_rejection(
        "APPLICATION-STRUCT-01",
        {
            "internal/application/order/command/create_order_command.go": _COMMAND,
            "internal/application/order/command/create_order_command_handler.go": _HANDLER,
        },
        {
            "internal/application/order/command/create_order_command.go": _COMMAND,
            "internal/application/order/command/create_order_command_handler.go": _COMMAND + "\n" + _HANDLER,
        },
    )


def _application_structure_rejects_missing_command():
    return assert_rejection(
        "APPLICATION-STRUCT-01",
        {
            "internal/application/order/command/create_order_command.go": _COMMAND,
            "internal/application/order/command/create_order_command_handler.go": _HANDLER,
        },
        {"internal/application/order/command/create_order_command_handler.go": _HANDLER},
    )


def _application_single_type_accepts():
    broken = _HANDLER + "\ntype CancelOrderCommandHandler struct{}\n"
    return assert_rejection(
        "APPLICATION-STRUCT-02",
        {
            "internal/application/order/command/create_order_command.go": _COMMAND,
            "internal/application/order/command/create_order_command_handler.go": _HANDLER,
        },
        {
            "internal/application/order/command/create_order_command.go": _COMMAND,
            "internal/application/order/command/create_order_command_handler.go": broken,
        },
    )


def _application_design_accepts():
    good_handler = """package command

type CreateOrderCommandHandler struct{}

func (h *CreateOrderCommandHandler) Handle() {
}
"""
    broken_handler = """package command

import \"example.test/project/internal/domain/order\"

type CreateOrderCommandHandler struct{}

func (h *CreateOrderCommandHandler) Handle() {
\t_, _ = order.NewOrder(\"id\")
}
"""
    return assert_rejection(
        "APPLICATION-DESIGN-01",
        {
            "internal/domain/order/order.go": _ORDER,
            "internal/application/order/command/create_order_command_handler.go": good_handler,
        },
        {
            "internal/domain/order/order.go": _ORDER,
            "internal/application/order/command/create_order_command_handler.go": broken_handler,
        },
    )


RULES = (
    ("VCONF-APPLICATION-01", "a command declared in its handler file is rejected", _application_structure_accepts_embedded_command),
    ("VCONF-APPLICATION-02", "a handler without its command file is rejected", _application_structure_rejects_missing_command),
    ("VCONF-APPLICATION-03", "a handler file with two handler types is rejected", _application_single_type_accepts),
    ("VCONF-APPLICATION-04", "a handler constructing an aggregate with New<Name> is rejected", _application_design_accepts),
)
