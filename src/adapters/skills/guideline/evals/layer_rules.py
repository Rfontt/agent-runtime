"""Layer normalization and execution-order rules."""

from __future__ import annotations

from scripts.layers import config_matches_layer, layer_from_catalog_path, ordered_layers

from .harness import expect


def aliases_are_normalized() -> str | None:
    return expect(
        ordered_layers(["http", "domain", "adapter"]) == ("domain", "adapters"),
        repr(ordered_layers(["http", "domain", "adapter"])),
    )


def order_is_canonical() -> str | None:
    return expect(
        ordered_layers(["adapters", "application", "domain"]) == ("domain", "application", "adapters"),
        repr(ordered_layers(["adapters", "application", "domain"])),
    )


def catalog_layers_are_recognized() -> str | None:
    cases = (
        (("go", "domain", "evals"), "domain"),
        (("go", "adapters", "http", "evals"), "adapters"),
        (("application", "evals"), "application"),
    )
    actual = tuple(layer_from_catalog_path(parts) for parts, _expected in cases)
    return expect(actual == ("domain", "adapters", "application"), repr(actual))


def generated_configs_map_to_layers() -> str | None:
    return expect(
        config_matches_layer("adapters-http-request", "adapters")
        and not config_matches_layer("adapters-http-request", "application"),
        "generated config names do not map to layers",
    )


RULES = (
    ("LAYER-01", "layer aliases normalize to the canonical names", aliases_are_normalized),
    ("LAYER-02", "requested layers run domain, application, adapters", order_is_canonical),
    ("LAYER-03", "catalog paths expose their layer", catalog_layers_are_recognized),
    ("LAYER-04", "adapter config names map to the adapters layer", generated_configs_map_to_layers),
)
