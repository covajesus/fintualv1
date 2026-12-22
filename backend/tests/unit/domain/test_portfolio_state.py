from decimal import Decimal

import pytest

from app.domain.allocation import Allocation
from app.domain.exceptions import (
    AllocationNotDefinedError,
    InvalidAllocationError,
    InvalidAmountError,
    InvalidPortfolioError,
    InvalidQuantityError,
    MixedCurrencyError,
    PriceUnavailableError,
)
from app.domain.holding import Holding
from app.domain.money import Money
from app.domain.portfolio import Portfolio
from app.domain.rebalance_plan import ShareMode
from tests.unit.domain.builders import portfolio, snapshots, stock, sym, usd


class TestConstruction:
    def test_defaults(self) -> None:
        p = Portfolio(id="p", name="  Growth ", currency="usd")
        assert p.name == "Growth"
        assert p.currency == "USD"
        assert p.share_mode is ShareMode.FRACTIONAL
        assert p.cash == usd(0)
        assert p.allocation is None
        assert p.allocation_version == 0
        assert p.holdings == {}

    @pytest.mark.parametrize("name", ["", "   ", "x" * 101])
    def test_rejects_invalid_names(self, name: str) -> None:
        with pytest.raises(InvalidPortfolioError):
            Portfolio(id="p", name=name, currency="USD")

    def test_rejects_negative_cash(self) -> None:
        with pytest.raises(InvalidAmountError):
            Portfolio(id="p", name="P", currency="USD", cash=usd(-1))

    def test_rejects_cash_in_other_currency(self) -> None:
        with pytest.raises(MixedCurrencyError):
            Portfolio(id="p", name="P", currency="USD", cash=Money("1", "EUR"))

    def test_rejects_negative_allocation_version(self) -> None:
        with pytest.raises(InvalidPortfolioError):
            Portfolio(id="p", name="P", currency="USD", allocation_version=-1)

    def test_duplicated_holdings_are_consolidated(self) -> None:
        p = Portfolio(
            id="p",
            name="P",
            currency="USD",
            holdings=[Holding(stock("AAPL"), 2), Holding(stock("aapl"), "1.5")],
        )
        assert list(p.holdings) == [sym("AAPL")]
        assert p.quantity_of(sym("AAPL")) == Decimal("3.5")

    def test_zero_quantity_holding_is_not_a_position(self) -> None:
        p = portfolio(holdings={"AAPL": 0})
        assert p.holdings == {}
        assert p.quantity_of(sym("AAPL")) == 0

    def test_whole_mode_rejects_fractional_holdings(self) -> None:
        with pytest.raises(InvalidQuantityError):
            portfolio(holdings={"AAPL": "1.5"}, share_mode=ShareMode.WHOLE)


class TestCommands:
    def test_deposit_adds_cash(self) -> None:
        p = portfolio(cash=10)
        p.deposit(usd("990.00"))
        assert p.cash == usd(1000)

    @pytest.mark.parametrize("amount", [usd(0), usd(-5), Money("10", "EUR")])
    def test_deposit_must_be_positive_and_same_currency(self, amount: Money) -> None:
        with pytest.raises(InvalidAmountError):
            portfolio().deposit(amount)

    def test_upsert_replaces_quantity_and_zero_removes(self) -> None:
        p = portfolio(holdings={"AAPL": 2})
        p.upsert_holding(stock("AAPL"), "5")
        assert p.quantity_of(sym("AAPL")) == 5
        p.upsert_holding(stock("AAPL"), 0)
        assert sym("AAPL") not in p.holdings

    def test_upsert_validations(self) -> None:
        with pytest.raises(InvalidQuantityError):
            portfolio().upsert_holding(stock("AAPL"), "-1")
        with pytest.raises(InvalidQuantityError):
            portfolio(share_mode=ShareMode.WHOLE).upsert_holding(stock("AAPL"), "0.5")
        with pytest.raises(MixedCurrencyError):
            portfolio().upsert_holding(stock("AAPL", "EUR"), "1")

    def test_set_allocation_replaces_and_bumps_version(self) -> None:
        p = portfolio(allocation={"META": 40, "AAPL": 60})
        p.set_allocation(Allocation.from_pairs([("MSFT", "100")]))
        assert p.allocation is not None
        assert p.allocation.symbols == {sym("MSFT")}
        assert p.allocation_version == 1

    def test_invalid_allocation_never_reaches_the_portfolio(self) -> None:
        p = portfolio(allocation={"META": 40, "AAPL": 60})
        with pytest.raises(InvalidAllocationError):
            p.set_allocation(Allocation.from_pairs([("META", "40"), ("AAPL", "50")]))
        assert p.allocation_version == 0
        assert p.allocation is not None
        assert p.allocation.symbols == {sym("META"), sym("AAPL")}

    def test_set_allocation_requires_an_allocation(self) -> None:
        with pytest.raises(AllocationNotDefinedError):
            portfolio().set_allocation(None)  # type: ignore[arg-type]


class TestQueries:
    def test_total_value(self) -> None:
        p = portfolio(holdings={"META": 6, "AAPL": 2}, cash="10.50")
        assert p.total_value(snapshots({"META": 100, "AAPL": 200})) == usd("1010.50")

    def test_total_value_never_partial(self) -> None:
        p = portfolio(holdings={"META": 6, "AAPL": 2})
        with pytest.raises(PriceUnavailableError):
            p.total_value(snapshots({"META": 100}))

    def test_zero_priced_holding_is_worth_nothing(self) -> None:
        p = portfolio(holdings={"META": 6}, cash=5)
        assert p.total_value(snapshots({"META": 0})) == usd(5)

    def test_assets_to_price_include_holdings_and_positive_allocation(self) -> None:
        p = portfolio(holdings={"TSLA": 1}, allocation={"META": 0, "AAPL": 100})
        assert [str(a.symbol) for a in p.assets_to_price()] == ["AAPL", "TSLA"]
