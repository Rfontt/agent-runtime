"""Artifact rules: how artifacts are named, derived and merged into the contract."""

from __future__ import annotations

from typing import Optional

from .harness import expect, load_module

ADD_ARTIFACTS = load_module("add-artifacts.py")


def accepts_a_valid_artifact_set() -> Optional[str]:
    errors = ADD_ARTIFACTS.validate_artifacts([
        {"kind": "aggregate", "name": "Product", "slug": "product"},
        {"kind": "command", "name": "CreateProduct", "slug": "create_product"},
        {"kind": "http_endpoint", "name": "ProductsApi", "slug": "products_api", "route": "/products", "method": "POST"},
    ])
    return expect(not errors, "; ".join(errors))


def rejects_a_slug_that_does_not_derive_from_the_name() -> Optional[str]:
    errors = ADD_ARTIFACTS.validate_artifacts([
        {"kind": "command", "name": "CreateProduct", "slug": "product_create"},
    ])
    return expect(
        any("slug" in error and "create_product" in error for error in errors),
        "a slug that is not the snake_case of the name was accepted",
    )


def rejects_a_kebab_slug() -> Optional[str]:
    errors = ADD_ARTIFACTS.validate_artifacts([
        {"kind": "command", "name": "CreateProduct", "slug": "create-product"},
    ])
    return expect(
        any("slug" in error for error in errors),
        "a hyphenated slug was accepted, and it becomes an illegal file name downstream",
    )


def rejects_an_http_endpoint_without_a_route() -> Optional[str]:
    errors = ADD_ARTIFACTS.validate_artifacts([
        {"kind": "http_endpoint", "name": "ProductsApi", "slug": "products_api", "method": "POST"},
    ])
    return expect(
        any("route" in error for error in errors),
        "an http_endpoint without a route was accepted",
    )


def rejects_an_http_endpoint_without_a_method() -> Optional[str]:
    errors = ADD_ARTIFACTS.validate_artifacts([
        {"kind": "http_endpoint", "name": "ProductsApi", "slug": "products_api", "route": "/products"},
    ])
    return expect(
        any("method" in error for error in errors),
        "an http_endpoint without a method was accepted",
    )


def rejects_a_duplicated_name() -> Optional[str]:
    errors = ADD_ARTIFACTS.validate_artifacts([
        {"kind": "aggregate", "name": "Product", "slug": "product"},
        {"kind": "command", "name": "Product", "slug": "product"},
    ])
    return expect(
        any("duplicated" in error for error in errors),
        "a duplicated artifact name was accepted",
    )


def preserves_the_user_given_name_verbatim() -> Optional[str]:
    artifacts = [{"kind": "aggregate", "name": "URLParser", "slug": "u_r_l_parser"}]
    errors = ADD_ARTIFACTS.validate_artifacts(artifacts)
    if errors:
        return "; ".join(errors)
    merged = ADD_ARTIFACTS.merge({"artifacts": []}, artifacts)
    return expect(
        merged["artifacts"][0]["name"] == "URLParser",
        "the merged artifact name was rewritten",
    )


RULES = (
    ("ARTIFACT-01", "a valid artifact set is accepted", accepts_a_valid_artifact_set),
    ("ARTIFACT-02", "a slug that is not the snake_case of the name is rejected", rejects_a_slug_that_does_not_derive_from_the_name),
    ("ARTIFACT-03", "a hyphenated slug is rejected", rejects_a_kebab_slug),
    ("ARTIFACT-04", "an http_endpoint without a route is rejected", rejects_an_http_endpoint_without_a_route),
    ("ARTIFACT-05", "an http_endpoint without a method is rejected", rejects_an_http_endpoint_without_a_method),
    ("ARTIFACT-06", "a duplicated artifact name is rejected", rejects_a_duplicated_name),
    ("ARTIFACT-07", "the user-given name is preserved verbatim", preserves_the_user_given_name_verbatim),
)
