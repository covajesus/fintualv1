"""End-to-end backend flow: HTTP -> use cases -> MySQL, with the demo price provider."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_clock, get_uow
from app.api.main import create_app
from app.infrastructure.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from tests.fakes import FixedClock

pytestmark = pytest.mark.integration


@pytest.fixture
def client(session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    app = create_app()
    app.dependency_overrides[get_uow] = lambda: SqlAlchemyUnitOfWork(session_factory)
    app.dependency_overrides[get_clock] = FixedClock
    with TestClient(app) as test_client:
        yield test_client


def test_onboarding_to_first_rebalance(client: TestClient) -> None:
    created = client.post(
        "/portfolios", json={"name": "Growth", "currency": "USD", "share_mode": "FRACTIONAL"}
    )
    assert created.status_code == 201
    pid = created.json()["id"]

    no_allocation = client.post(f"/portfolios/{pid}/rebalances/calculate", json={})
    assert no_allocation.status_code == 409

    allocation = client.put(
        f"/portfolios/{pid}/allocation",
        json={
            "allocations": [
                {"symbol": "META", "percentage": "40"},
                {"symbol": "AAPL", "percentage": "60"},
            ]
        },
    )
    assert allocation.json()["allocation_version"] == 1

    deposit = client.post(f"/portfolios/{pid}/deposits", json={"amount": "1000", "currency": "USD"})
    assert deposit.json()["cash"] == "1000.00"

    plan = client.post(
        f"/portfolios/{pid}/rebalances/calculate", json={"mode": "FULL", "cash_to_invest": "0"}
    ).json()
    assert [(o["side"], o["symbol"], o["amount"]) for o in plan["orders"]] == [
        ("BUY", "AAPL", "600.00"),
        ("BUY", "META", "400.00"),
    ]
    assert plan["unallocated_cash"] == "0.00"

    # The calculation is read-only: the stored portfolio is unchanged.
    stored = client.get(f"/portfolios/{pid}").json()
    assert stored["cash"] == "1000.00"
    assert stored["holdings"] == []
    assert [p["id"] for p in client.get("/portfolios").json()] == [pid]


def test_whole_portfolio_with_positions(client: TestClient) -> None:
    pid = client.post(
        "/portfolios", json={"name": "Whole", "currency": "USD", "share_mode": "WHOLE"}
    ).json()["id"]
    client.put(
        f"/portfolios/{pid}/allocation",
        json={"allocations": [{"symbol": "AAPL", "percentage": "100"}]},
    )
    client.put(f"/portfolios/{pid}/holdings/META", json={"quantity": "2", "currency": "USD"})
    plan = client.post(f"/portfolios/{pid}/rebalances/calculate", json={}).json()
    assert [(o["side"], o["symbol"], o["quantity"], o["reason"]) for o in plan["orders"]] == [
        ("SELL", "META", "2", "EXIT_POSITION"),
        ("BUY", "AAPL", "3", "NEW_POSITION"),
    ]
    assert plan["unallocated_cash"] == "100.00"
