"""HTTP contract tests: real FastAPI app, in-memory unit of work and fixed clock."""

from collections.abc import Callable, Iterator
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_clock, get_price_provider, get_uow
from app.api.main import create_app
from app.application.ports.price_provider import PriceProvider
from app.infrastructure.pricing.in_memory_price_provider import InMemoryPriceProvider
from tests.fakes import FakeUnitOfWork, FixedClock, InMemoryPortfolioRepository, StaticPriceProvider

SetProvider = Callable[[PriceProvider], None]


@pytest.fixture
def api() -> Iterator[tuple[TestClient, SetProvider]]:
    app = create_app()
    repository = InMemoryPortfolioRepository()
    clock = FixedClock()
    provider: dict[str, PriceProvider] = {"current": InMemoryPriceProvider(clock)}
    app.dependency_overrides[get_uow] = lambda: FakeUnitOfWork(repository)
    app.dependency_overrides[get_clock] = lambda: clock
    app.dependency_overrides[get_price_provider] = lambda: provider["current"]

    def set_provider(new: PriceProvider) -> None:
        provider["current"] = new

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, set_provider


@pytest.fixture
def client(api: tuple[TestClient, SetProvider]) -> TestClient:
    return api[0]


def create(client: TestClient, share_mode: str = "FRACTIONAL", currency: str = "USD") -> str:
    response = client.post(
        "/portfolios", json={"name": "Growth", "currency": currency, "share_mode": share_mode}
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def allocate(client: TestClient, pid: str, pairs: dict[str, str]) -> Any:
    return client.put(
        f"/portfolios/{pid}/allocation",
        json={"allocations": [{"symbol": s, "percentage": p} for s, p in pairs.items()]},
    )


def deposit(client: TestClient, pid: str, amount: Any) -> Any:
    return client.post(f"/portfolios/{pid}/deposits", json={"amount": amount, "currency": "USD"})


def calculate(client: TestClient, pid: str, **body: Any) -> Any:
    return client.post(f"/portfolios/{pid}/rebalances/calculate", json=body)


def assert_error(response: Any, status: int, code: str) -> None:
    assert response.status_code == status, response.text
    body = response.json()
    assert body["error"]["code"] == code
    assert body["error"]["message"]


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


class TestPortfolios:
    @pytest.mark.parametrize("share_mode", ["FRACTIONAL", "WHOLE"])
    def test_create_and_get(self, client: TestClient, share_mode: str) -> None:
        pid = create(client, share_mode)
        body = client.get(f"/portfolios/{pid}").json()
        assert body == {
            "id": pid,
            "name": "Growth",
            "currency": "USD",
            "share_mode": share_mode,
            "cash": "0.00",
            "allocation": None,
            "allocation_version": 0,
            "holdings": [],
        }

    def test_list(self, client: TestClient) -> None:
        first, second = create(client), create(client, currency="EUR")
        assert [p["id"] for p in client.get("/portfolios").json()] == [first, second]

    @pytest.mark.parametrize(
        ("payload", "code"),
        [
            ({"name": "", "currency": "USD"}, "VALIDATION_ERROR"),
            ({"name": "A", "currency": "CLP"}, "UNSUPPORTED_CURRENCY"),
            ({"name": "A", "currency": "USD", "share_mode": "HALF"}, "VALIDATION_ERROR"),
        ],
    )
    def test_create_validation(
        self, client: TestClient, payload: dict[str, str], code: str
    ) -> None:
        assert_error(client.post("/portfolios", json=payload), 422, code)

    def test_unknown_portfolio_is_404(self, client: TestClient) -> None:
        assert_error(client.get("/portfolios/nope"), 404, "PORTFOLIO_NOT_FOUND")
        assert_error(deposit(client, "nope", "10"), 404, "PORTFOLIO_NOT_FOUND")
        assert_error(calculate(client, "nope"), 404, "PORTFOLIO_NOT_FOUND")

    def test_unknown_route_uses_error_format(self, client: TestClient) -> None:
        assert_error(client.get("/nothing-here"), 404, "NOT_FOUND")


class TestAllocationDepositsHoldings:
    def test_set_and_replace_allocation(self, client: TestClient) -> None:
        pid = create(client)
        assert allocate(client, pid, {"meta": "40", "AAPL": "60"}).status_code == 200
        body = allocate(client, pid, {"MSFT": "100"}).json()
        assert body["allocation"] == [{"symbol": "MSFT", "percentage": "100"}]
        assert body["allocation_version"] == 2

    @pytest.mark.parametrize(
        ("pairs", "code"),
        [
            ({"META": "40", "AAPL": "50"}, "INVALID_ALLOCATION"),
            ({"META": "-10", "AAPL": "110"}, "VALIDATION_ERROR"),
            ({"BAD SYMBOL": "100"}, "INVALID_SYMBOL"),
        ],
    )
    def test_invalid_allocation(self, client: TestClient, pairs: dict[str, str], code: str) -> None:
        pid = create(client)
        assert_error(allocate(client, pid, pairs), 422, code)
        assert client.get(f"/portfolios/{pid}").json()["allocation_version"] == 0

    def test_duplicated_symbols_after_normalization(self, client: TestClient) -> None:
        pid = create(client)
        response = client.put(
            f"/portfolios/{pid}/allocation",
            json={
                "allocations": [
                    {"symbol": "aapl", "percentage": "50"},
                    {"symbol": "AAPL", "percentage": "50"},
                ]
            },
        )
        assert_error(response, 422, "INVALID_ALLOCATION")

    def test_empty_allocation(self, client: TestClient) -> None:
        pid = create(client)
        response = client.put(f"/portfolios/{pid}/allocation", json={"allocations": []})
        assert_error(response, 422, "VALIDATION_ERROR")

    def test_deposit(self, client: TestClient) -> None:
        pid = create(client)
        assert deposit(client, pid, "1000.00").json()["cash"] == "1000.00"
        assert deposit(client, pid, "0.10").json()["cash"] == "1000.10"

    @pytest.mark.parametrize("amount", ["0", "-5", 10.5])
    def test_invalid_deposits(self, client: TestClient, amount: Any) -> None:
        pid = create(client)
        assert_error(deposit(client, pid, amount), 422, "VALIDATION_ERROR")

    def test_deposit_in_other_currency(self, client: TestClient) -> None:
        pid = create(client)
        response = client.post(
            f"/portfolios/{pid}/deposits", json={"amount": "5", "currency": "EUR"}
        )
        assert_error(response, 422, "INVALID_AMOUNT")

    def test_upsert_holding(self, client: TestClient) -> None:
        pid = create(client)
        url = f"/portfolios/{pid}/holdings/aapl"
        body = client.put(url, json={"quantity": "1.50000000", "currency": "USD"}).json()
        assert body["holdings"] == [{"symbol": "AAPL", "quantity": "1.5", "asset_class": "STOCK"}]
        body = client.put(url, json={"quantity": "0", "currency": "USD"}).json()
        assert body["holdings"] == []

    def test_fractional_holding_in_whole_portfolio(self, client: TestClient) -> None:
        pid = create(client, "WHOLE")
        response = client.put(
            f"/portfolios/{pid}/holdings/AAPL", json={"quantity": "1.5", "currency": "USD"}
        )
        assert_error(response, 422, "INVALID_QUANTITY")

    def test_negative_holding(self, client: TestClient) -> None:
        pid = create(client)
        response = client.put(
            f"/portfolios/{pid}/holdings/AAPL", json={"quantity": "-1", "currency": "USD"}
        )
        assert_error(response, 422, "VALIDATION_ERROR")


class TestRebalance:
    def test_first_deposit_full_fractional(self, client: TestClient) -> None:
        pid = create(client)
        allocate(client, pid, {"META": "40", "AAPL": "60"})
        deposit(client, pid, "1000")
        response = calculate(client, pid, mode="FULL", cash_to_invest="0.00")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["orders"] == [
            {
                "symbol": "AAPL",
                "side": "BUY",
                "quantity": "3",
                "amount": "600.00",
                "price": "200",
                "current_weight_pct": "0",
                "target_weight_pct": "60",
                "reason": "NEW_POSITION",
            },
            {
                "symbol": "META",
                "side": "BUY",
                "quantity": "1.14285714",
                "amount": "400.00",
                "price": "350",
                "current_weight_pct": "0",
                "target_weight_pct": "40",
                "reason": "NEW_POSITION",
            },
        ]
        assert body["unallocated_cash"] == "0.00"
        assert body["cash_before"] == "1000.00"
        assert body["total_value"] == "1000.00"
        assert body["warnings"] == []
        assert body["skipped"] == []
        assert body["expires_at"] > body["calculated_at"]
        assert {p["symbol"] for p in body["positions"]} == {"AAPL", "META"}

    def test_whole_mode_shows_residual_cash(self, client: TestClient) -> None:
        pid = create(client, "WHOLE")
        allocate(client, pid, {"META": "40", "AAPL": "60"})
        deposit(client, pid, "1000")
        body = calculate(client, pid).json()
        assert [(o["symbol"], o["quantity"], o["amount"]) for o in body["orders"]] == [
            ("AAPL", "3", "600.00"),
            ("META", "1", "350.00"),
        ]
        assert body["unallocated_cash"] == "50.00"

    def test_invest_only_never_sells_and_does_not_mutate(self, client: TestClient) -> None:
        pid = create(client)
        allocate(client, pid, {"META": "40", "AAPL": "60"})
        client.put(f"/portfolios/{pid}/holdings/META", json={"quantity": "6", "currency": "USD"})
        body = calculate(client, pid, mode="INVEST_ONLY", cash_to_invest="100.00").json()
        assert {o["side"] for o in body["orders"]} == {"BUY"}
        assert body["mode"] == "INVEST_ONLY"
        portfolio = client.get(f"/portfolios/{pid}").json()
        assert portfolio["cash"] == "0.00"
        assert portfolio["holdings"][0]["quantity"] == "6"

    def test_full_mode_sells_overweight(self, client: TestClient) -> None:
        pid = create(client)
        allocate(client, pid, {"META": "40", "AAPL": "60"})
        client.put(f"/portfolios/{pid}/holdings/META", json={"quantity": "6", "currency": "USD"})
        body = calculate(client, pid, mode="FULL").json()
        assert [(o["side"], o["reason"]) for o in body["orders"]] == [
            ("SELL", "OVERWEIGHT"),
            ("BUY", "NEW_POSITION"),
        ]

    def test_without_allocation_is_409(self, client: TestClient) -> None:
        assert_error(calculate(client, create(client)), 409, "ALLOCATION_NOT_DEFINED")

    def test_no_funds_returns_empty_plan_with_warning(self, client: TestClient) -> None:
        pid = create(client)
        allocate(client, pid, {"META": "40", "AAPL": "60"})
        body = calculate(client, pid).json()
        assert body["orders"] == []
        assert [w["code"] for w in body["warnings"]] == ["NO_FUNDS"]

    @pytest.mark.parametrize("cash_to_invest", ["-1", 10.5])
    def test_invalid_cash_to_invest(self, client: TestClient, cash_to_invest: Any) -> None:
        pid = create(client)
        allocate(client, pid, {"META": "100"})
        assert_error(calculate(client, pid, cash_to_invest=cash_to_invest), 422, "VALIDATION_ERROR")

    def test_unavailable_price_is_409(self, client: TestClient) -> None:
        pid = create(client)
        allocate(client, pid, {"UNKNOWN": "100"})
        deposit(client, pid, "10")
        assert_error(calculate(client, pid), 409, "PRICE_UNAVAILABLE")

    def test_stale_price_is_409(self, api: tuple[TestClient, SetProvider]) -> None:
        client, set_provider = api
        set_provider(StaticPriceProvider({"META": "100"}, age=timedelta(hours=2)))
        pid = create(client)
        allocate(client, pid, {"META": "100"})
        deposit(client, pid, "10")
        assert_error(calculate(client, pid), 409, "STALE_PRICE")

    def test_negative_provider_price_is_422(self, api: tuple[TestClient, SetProvider]) -> None:
        client, set_provider = api
        set_provider(StaticPriceProvider({"META": "-3"}))
        pid = create(client)
        allocate(client, pid, {"META": "100"})
        deposit(client, pid, "10")
        assert_error(calculate(client, pid), 422, "INVALID_PRICE")

    def test_zero_price_warns_and_skips(self, api: tuple[TestClient, SetProvider]) -> None:
        client, set_provider = api
        set_provider(StaticPriceProvider({"META": "0", "AAPL": "200"}))
        pid = create(client)
        allocate(client, pid, {"META": "40", "AAPL": "60"})
        deposit(client, pid, "1000")
        body = calculate(client, pid).json()
        assert [w["code"] for w in body["warnings"]] == ["ZERO_PRICE"]
        assert [(o["symbol"], o["amount"]) for o in body["orders"]] == [("AAPL", "1000.00")]

    def test_skipped_symbols_are_reported(self, api: tuple[TestClient, SetProvider]) -> None:
        client, _ = api
        pid = create(client)
        allocate(client, pid, {"META": "40", "AAPL": "60"})
        client.put(f"/portfolios/{pid}/holdings/AAPL", json={"quantity": "3", "currency": "USD"})
        client.put(f"/portfolios/{pid}/holdings/META", json={"quantity": "1.14", "currency": "USD"})
        body = calculate(client, pid).json()
        assert body["orders"] == []
        assert {(s["symbol"], s["reason"]) for s in body["skipped"]} == {
            ("META", "BELOW_MIN_TRADE"),
            ("AAPL", "BELOW_MIN_TRADE"),
        }
        assert all(Decimal(s["diff_amount"]) for s in body["skipped"])

    def test_unexpected_errors_do_not_leak_details(
        self, api: tuple[TestClient, SetProvider]
    ) -> None:
        client, set_provider = api

        class Broken:
            def get_snapshots(self, assets: Any) -> Any:
                raise RuntimeError("secret connection string")

        set_provider(Broken())
        pid = create(client)
        allocate(client, pid, {"META": "100"})
        response = calculate(client, pid)
        assert_error(response, 500, "INTERNAL_ERROR")
        assert "secret" not in response.text


def test_openapi_documents_decimal_strings(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    example = schema["components"]["schemas"]["DepositRequest"]["examples"][0]
    assert example == {"amount": "1000.00", "currency": "USD"}
