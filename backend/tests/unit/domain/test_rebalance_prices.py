"""Price scenarios: zero, negative, missing, stale and inconsistent snapshots."""

from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.exceptions import (
    InvalidPriceError,
    InvalidPriceSnapshotError,
    PriceUnavailableError,
    StalePriceError,
)
from app.domain.policies import KeepAsCashPolicy
from app.domain.rebalance_config import RebalanceConfig
from app.domain.rebalance_plan import OrderReason, OrderSide, WarningCode
from tests.unit.domain.builders import (
    NOW,
    assert_cash_invariant,
    orders_by_symbol,
    portfolio,
    snapshot,
    snapshots,
    sym,
    usd,
)

BUY, SELL = OrderSide.BUY, OrderSide.SELL
THREE_WAY = {"META": 40, "AAPL": 30, "MSFT": 30}


class TestZeroPrice:
    def test_zero_priced_symbol_gets_no_order_and_a_warning(self) -> None:
        p = portfolio(holdings={"META": 5, "AAPL": 2}, allocation={"META": 40, "AAPL": 60})
        plan = p.rebalance(snapshots({"META": 0, "AAPL": 200}), now=NOW)
        assert all(o.symbol != sym("META") for o in plan.orders)
        assert [(w.code, w.symbol) for w in plan.warnings] == [
            (WarningCode.ZERO_PRICE, sym("META"))
        ]
        assert_cash_invariant(plan)

    def test_default_policy_redistributes_proportionally(self) -> None:
        """META 40% at $0 -> AAPL 30% and MSFT 30% become 50% / 50%."""
        p = portfolio(cash=1000, allocation=THREE_WAY)
        plan = p.rebalance(snapshots({"META": 0, "AAPL": 100, "MSFT": 250}), now=NOW)
        assert orders_by_symbol(plan) == {
            "AAPL": (BUY, Decimal("5"), Decimal("500.00")),
            "MSFT": (BUY, Decimal("2"), Decimal("500.00")),
        }
        assert {o.target_weight_pct for o in plan.orders} == {Decimal("50")}
        assert plan.unallocated_cash == usd(0)

    def test_keep_as_cash_policy_leaves_the_weight_unallocated(self) -> None:
        p = portfolio(cash=1000, allocation=THREE_WAY)
        config = RebalanceConfig(zero_price_policy=KeepAsCashPolicy())
        plan = p.rebalance(snapshots({"META": 0, "AAPL": 100, "MSFT": 250}), now=NOW, config=config)
        assert orders_by_symbol(plan) == {
            "AAPL": (BUY, Decimal("3"), Decimal("300.00")),
            "MSFT": (BUY, Decimal("1.2"), Decimal("300.00")),
        }
        assert plan.unallocated_cash == usd(400)
        assert_cash_invariant(plan)

    def test_all_allocated_at_zero_still_exits_other_positions(self) -> None:
        p = portfolio(holdings={"META": 3, "TSLA": 2}, cash=10, allocation={"META": 100})
        plan = p.rebalance(snapshots({"META": 0, "TSLA": 50}), now=NOW)
        assert orders_by_symbol(plan) == {"TSLA": (SELL, Decimal("2"), Decimal("100.00"))}
        assert plan.orders[0].reason is OrderReason.EXIT_POSITION
        assert [w.code for w in plan.warnings] == [
            WarningCode.NO_TRADEABLE_STOCKS,
            WarningCode.ZERO_PRICE,
        ]
        assert plan.unallocated_cash == usd(110)
        assert_cash_invariant(plan)

    def test_zero_priced_holding_outside_allocation_is_not_sold(self) -> None:
        p = portfolio(holdings={"DEAD": 100, "AAPL": 5}, allocation={"AAPL": 100})
        plan = p.rebalance(snapshots({"DEAD": 0, "AAPL": 200}), now=NOW)
        assert plan.orders == []
        assert [(w.code, w.symbol) for w in plan.warnings] == [
            (WarningCode.ZERO_PRICE, sym("DEAD"))
        ]

    def test_only_zero_priced_value_means_no_funds(self) -> None:
        p = portfolio(holdings={"META": 3}, allocation={"META": 100})
        plan = p.rebalance(snapshots({"META": 0}), now=NOW)
        assert plan.orders == []
        assert {w.code for w in plan.warnings} == {WarningCode.ZERO_PRICE, WarningCode.NO_FUNDS}


class TestCorruptOrMissingPrices:
    def setup_method(self) -> None:
        self.portfolio = portfolio(
            holdings={"META": 6, "AAPL": 2}, allocation={"META": 40, "AAPL": 60}
        )

    def test_negative_price_never_reaches_the_domain_as_a_snapshot(self) -> None:
        with pytest.raises(InvalidPriceError):
            snapshot("META", "-1")

    def test_missing_snapshot_aborts_without_partial_plan(self) -> None:
        with pytest.raises(PriceUnavailableError):
            self.portfolio.rebalance(snapshots({"META": 100}), now=NOW)

    def test_missing_snapshot_for_allocated_but_not_held_symbol(self) -> None:
        p = portfolio(cash=100, allocation={"META": 40, "AAPL": 60})
        with pytest.raises(PriceUnavailableError):
            p.rebalance(snapshots({"META": 100}), now=NOW)

    def test_stale_snapshot(self) -> None:
        prices = snapshots({"META": 100})
        prices[sym("AAPL")] = snapshot("AAPL", 200, age=timedelta(minutes=16))
        with pytest.raises(StalePriceError):
            self.portfolio.rebalance(prices, now=NOW)

    def test_custom_price_age(self) -> None:
        prices = snapshots({"META": 100})
        prices[sym("AAPL")] = snapshot("AAPL", 200, age=timedelta(minutes=16))
        config = RebalanceConfig(max_price_age=timedelta(hours=1))
        plan = self.portfolio.rebalance(prices, now=NOW, config=config)
        assert plan.expires_at == NOW + timedelta(hours=1)

    def test_future_snapshot(self) -> None:
        prices = snapshots({"META": 100})
        prices[sym("AAPL")] = snapshot("AAPL", 200, age=timedelta(seconds=-5))
        with pytest.raises(InvalidPriceSnapshotError):
            self.portfolio.rebalance(prices, now=NOW)

    def test_snapshot_in_another_currency(self) -> None:
        prices = snapshots({"META": 100})
        prices[sym("AAPL")] = snapshot("AAPL", 200, currency="EUR")
        with pytest.raises(InvalidPriceSnapshotError):
            self.portfolio.rebalance(prices, now=NOW)

    def test_snapshot_keyed_under_the_wrong_symbol(self) -> None:
        prices = snapshots({"META": 100})
        prices[sym("AAPL")] = snapshot("MSFT", 200)
        with pytest.raises(InvalidPriceSnapshotError):
            self.portfolio.rebalance(prices, now=NOW)

    def test_naive_now_is_a_programming_error(self) -> None:
        with pytest.raises(ValueError, match="timezone-aware"):
            self.portfolio.rebalance(snapshots({"META": 1, "AAPL": 1}), now=datetime(2026, 1, 1))

    def test_a_falling_positive_price_is_never_an_error(self) -> None:
        plan = self.portfolio.rebalance(snapshots({"META": "0.01", "AAPL": 200}), now=NOW)
        assert plan.warnings == []
        assert_cash_invariant(plan)
