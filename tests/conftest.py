from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from tests.support.null_generator import NullGenerator
from transaction_summary.api import dependencies as auth_deps
from transaction_summary.api.app import create_app
from transaction_summary.generators.registry import register

register("null", NullGenerator)


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client():
    """Unauthenticated client — exercises the real deny-all-by-default dependency.

    Deliberately owns its own app instance rather than depending on the shared `app` fixture:
    `dependency_overrides` is mutable state on the FastAPI app object, so a test requesting both
    `client` and `authenticated_client` must not have them silently share one app, or the
    override applied for one leaks onto the other.
    """
    return TestClient(create_app())


@pytest.fixture
def authenticated_client():
    app = create_app()
    app.dependency_overrides[auth_deps.require_auth] = lambda: None
    return TestClient(app)


def assert_money_equal(actual: str, expected: str) -> None:
    assert Decimal(actual) == Decimal(expected), f"{actual!r} != {expected!r}"


def assert_shares_sum_to_100(categories: list[dict]) -> None:
    total = sum(Decimal(c["share_of_spending"]) for c in categories)
    assert total == Decimal("100.0"), f"shares sum to {total}, not 100.0"
