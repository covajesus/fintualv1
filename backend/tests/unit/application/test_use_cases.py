import logging
from datetime import timedelta
from decimal import Decimal

import pytest

from app.application.errors import PortfolioNotFoundError
from app.application.use_cases.calculate_rebalance import (
    CalculateRebalance,
    CalculateRebalanceCommand,
)
from app.application.use_cases.create_portfolio import CreatePortfolio, CreatePortfolioCommand
from app.application.use_cases.deposit_cash import DepositCash, DepositCashCommand
from app.application.use_cases.queries import GetPortfolio, ListPortfolios
from app.application.use_cases.set_allocation import SetAllocation, SetAllocationCommand
from app.application.use_cases.upsert_holding import UpsertHolding, UpsertHoldingCommand
from app.domain.exceptions import (
    AllocationNotDefinedError,
    InvalidAllocationError,
    InvalidAmountError,
    InvalidPriceError,
    InvalidQuantityError,
    PriceUnavailableError,
    StalePriceError,
)
from app.domain.money import Money
from app.domain.rebalance_plan import OrderSide, RebalanceMode, ShareMode
from app.domain.symbol import Symbol
from tests.fakes import FakeUnitOfWork, FixedClock, StaticPriceProvider

PRICES = {"META": "100", "AAPL": "200"}


@pytest.fixture
def uow() -> FakeUnitOfWork:
    return FakeUnitOfWork()


def create(uow: FakeUnitOfWork, share_mode: ShareMode = ShareMode.FRACTIONAL) -> str:
    portfolio = CreatePortfolio(uow, id_factory=lambda: "p-1").execute(
        CreatePortfolioCommand("Growth", "USD", share_mode)
    )
    return portfolio.id


def allocate(uow: FakeUnitOfWork, pid: str, pairs: dict[str, str]) -> None:
    SetAllocation(uow).execute(
        SetAllocationCommand(pid, [(s, Decimal(p)) for s, p in pairs.items()])
    )


def calculator(
    uow: FakeUnitOfWork, provider: StaticPriceProvider | None = None
) -> CalculateRebalance:
    return CalculateRebalance(uow, provider or StaticPriceProvider(PRICES), FixedClock())


class TestMutations:
    def test_create_portfolio_persists_and_commits(self, uow: FakeUnitOfWork) -> None:
        pid = create(uow, ShareMode.WHOLE)
        stored = GetPortfolio(uow).execute(pid)
        assert (stored.name, stored.currency, stored.share_mode) == (
            "Growth",
            "USD",
            ShareMode.WHOLE,
        )
        assert [p.id for p in ListPortfolios(uow).execute()] == [pid]
        assert uow.commits == 1

    def test_default_id_factory_generates_uuids(self, uow: FakeUnitOfWork) -> None:
        portfolio = CreatePortfolio(uow).execute(CreatePortfolioCommand("A", "EUR"))
        assert len(portfolio.id) == 36

    def test_set_allocation_and_version(self, uow: FakeUnitOfWork) -> None:
        pid = create(uow)
        allocate(uow, pid, {"META": "40", "AAPL": "60"})
        allocate(uow, pid, {"MSFT": "100"})
        stored = GetPortfolio(uow).execute(pid)
        assert stored.allocation_version == 2
        assert stored.allocation is not None
        assert stored.allocation.symbols == {Symbol("MSFT")}

    def test_invalid_allocation_changes_nothing(self, uow: FakeUnitOfWork) -> None:
        pid = create(uow)
        allocate(uow, pid, {"META": "40", "AAPL": "60"})
        with pytest.raises(InvalidAllocationError):
            allocate(uow, pid, {"META": "40", "AAPL": "50"})
        assert GetPortfolio(uow).execute(pid).allocation_version == 1

    def test_deposit(self, uow: FakeUnitOfWork) -> None:
        pid = create(uow)
        DepositCash(uow).execute(DepositCashCommand(pid, Decimal("1000.00"), "USD"))
        assert GetPortfolio(uow).execute(pid).cash == Money("1000", "USD")

    def test_failed_deposit_rolls_back(self, uow: FakeUnitOfWork) -> None:
        pid = create(uow)
        with pytest.raises(InvalidAmountError):
            DepositCash(uow).execute(DepositCashCommand(pid, Decimal("0"), "USD"))
        assert GetPortfolio(uow).execute(pid).cash.is_zero

    def test_upsert_holding_validates_share_mode(self, uow: FakeUnitOfWork) -> None:
        pid = create(uow, ShareMode.WHOLE)
        UpsertHolding(uow).execute(UpsertHoldingCommand(pid, "aapl", Decimal("3"), "USD"))
        assert GetPortfolio(uow).execute(pid).quantity_of(Symbol("AAPL")) == 3
        with pytest.raises(InvalidQuantityError):
            UpsertHolding(uow).execute(UpsertHoldingCommand(pid, "AAPL", Decimal("1.5"), "USD"))

    @pytest.mark.parametrize(
        "action",
        [
            lambda u: GetPortfolio(u).execute("missing"),
            lambda u: DepositCash(u).execute(DepositCashCommand("missing", Decimal(1), "USD")),
            lambda u: allocate(u, "missing", {"A": "100"}),
            lambda u: calculator(u).execute(CalculateRebalanceCommand("missing")),
        ],
    )
    def test_unknown_portfolio(self, uow: FakeUnitOfWork, action) -> None:  # type: ignore[no-untyped-def]
        with pytest.raises(PortfolioNotFoundError):
            action(uow)


class TestCalculateRebalance:
    def setup_pid(self, uow: FakeUnitOfWork) -> str:
        pid = create(uow)
        allocate(uow, pid, {"META": "40", "AAPL": "60"})
        UpsertHolding(uow).execute(UpsertHoldingCommand(pid, "META", Decimal("6"), "USD"))
        UpsertHolding(uow).execute(UpsertHoldingCommand(pid, "AAPL", Decimal("2"), "USD"))
        return pid

    def test_fetches_prices_once_in_batch_and_returns_plan(self, uow: FakeUnitOfWork) -> None:
        pid = self.setup_pid(uow)
        provider = StaticPriceProvider(PRICES)
        result = calculator(uow, provider).execute(CalculateRebalanceCommand(pid))
        assert provider.calls == [[Symbol("AAPL"), Symbol("META")]]
        assert [(o.side, str(o.symbol)) for o in result.plan.orders] == [
            (OrderSide.SELL, "META"),
            (OrderSide.BUY, "AAPL"),
        ]
        assert result.total_value == Money("1000", "USD")
        meta = next(p for p in result.positions if p.symbol == Symbol("META"))
        assert (meta.value, meta.current_weight_pct, meta.target_weight_pct) == (
            Money("600", "USD"),
            Decimal("60"),
            Decimal("40"),
        )

    def test_does_not_persist_anything(self, uow: FakeUnitOfWork) -> None:
        pid = self.setup_pid(uow)
        commits = uow.commits
        calculator(uow).execute(CalculateRebalanceCommand(pid, RebalanceMode.FULL, Decimal("500")))
        stored = GetPortfolio(uow).execute(pid)
        assert uow.commits == commits
        assert stored.cash.is_zero
        assert stored.quantity_of(Symbol("META")) == 6

    def test_invest_only_with_new_money(self, uow: FakeUnitOfWork) -> None:
        pid = self.setup_pid(uow)
        result = calculator(uow).execute(
            CalculateRebalanceCommand(pid, RebalanceMode.INVEST_ONLY, Decimal("100"))
        )
        assert all(o.side is OrderSide.BUY for o in result.plan.orders)

    def test_without_allocation(self, uow: FakeUnitOfWork) -> None:
        pid = create(uow)
        with pytest.raises(AllocationNotDefinedError):
            calculator(uow).execute(CalculateRebalanceCommand(pid))

    def test_missing_price_propagates_without_plan(self, uow: FakeUnitOfWork) -> None:
        pid = self.setup_pid(uow)
        with pytest.raises(PriceUnavailableError):
            calculator(uow, StaticPriceProvider({"META": "100"})).execute(
                CalculateRebalanceCommand(pid)
            )

    def test_stale_price_propagates(self, uow: FakeUnitOfWork) -> None:
        pid = self.setup_pid(uow)
        provider = StaticPriceProvider(PRICES, age=timedelta(hours=1))
        with pytest.raises(StalePriceError):
            calculator(uow, provider).execute(CalculateRebalanceCommand(pid))

    def test_negative_price_is_logged_and_propagated(
        self, uow: FakeUnitOfWork, caplog: pytest.LogCaptureFixture
    ) -> None:
        pid = self.setup_pid(uow)
        provider = StaticPriceProvider({"META": "-5", "AAPL": "200"})
        with (
            caplog.at_level(logging.ERROR, logger="app.application.use_cases.calculate_rebalance"),
            pytest.raises(InvalidPriceError),
        ):
            calculator(uow, provider).execute(CalculateRebalanceCommand(pid))
        assert "Corrupt market data" in caplog.text

    def test_zero_total_value_gives_zero_weights(self, uow: FakeUnitOfWork) -> None:
        pid = create(uow)
        allocate(uow, pid, {"META": "100"})
        result = calculator(uow).execute(CalculateRebalanceCommand(pid))
        assert result.positions[0].current_weight_pct == 0
        assert result.plan.orders == []
