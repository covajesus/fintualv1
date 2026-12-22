"""Minimum trade, drift tolerance, FULL vs INVEST_ONLY and buy funding."""

from datetime import timedelta
from decimal import Decimal

import pytest

from app.domain.rebalance_config import RebalanceConfig
from app.domain.rebalance_plan import (
    OrderSide,
    RebalanceMode,
    ShareMode,
    SkipReason,
    WarningCode,
)
from tests.unit.domain.builders import (
    NOW,
    apply_plan,
    assert_cash_invariant,
    orders_by_symbol,
    portfolio,
    snapshots,
    sym,
    usd,
)

BUY, SELL = OrderSide.BUY, OrderSide.SELL
INVEST_ONLY = RebalanceMode.INVEST_ONLY


class TestThresholds:
    def test_diff_below_min_trade_is_skipped(self) -> None:
        p = portfolio(
            holdings={"META": 4, "AAPL": 3}, cash="0.99", allocation={"META": 40, "AAPL": 60}
        )
        plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW)
        assert plan.orders == []
        assert {(s.symbol, s.reason) for s in plan.skipped} == {
            (sym("META"), SkipReason.BELOW_MIN_TRADE),
            (sym("AAPL"), SkipReason.BELOW_MIN_TRADE),
        }
        assert plan.unallocated_cash == usd("0.99")

    def test_diff_exactly_at_min_trade_generates_an_order(self) -> None:
        p = portfolio(holdings={"AAPL": 1}, cash="1.00", allocation={"AAPL": 100})
        plan = p.rebalance(snapshots({"AAPL": 200}), now=NOW)
        assert orders_by_symbol(plan) == {"AAPL": (BUY, Decimal("0.005"), Decimal("1.00"))}

    def test_exit_position_below_min_trade_still_sells_everything(self) -> None:
        p = portfolio(holdings={"AAPL": 5, "DUST": "0.001"}, allocation={"AAPL": 100})
        plan = p.rebalance(snapshots({"AAPL": 200, "DUST": 50}), now=NOW)
        assert orders_by_symbol(plan) == {"DUST": (SELL, Decimal("0.001"), Decimal("0.05"))}
        assert_cash_invariant(plan)

    def test_custom_min_trade_amount(self) -> None:
        p = portfolio(holdings={"META": 6, "AAPL": 2}, allocation={"META": 40, "AAPL": 60})
        config = RebalanceConfig(min_trade_amount=Decimal("250"))
        plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW, config=config)
        assert plan.orders == []
        assert {s.diff_amount for s in plan.skipped} == {usd(-200), usd(200)}

    def test_drift_tolerance_skips_close_enough_positions(self) -> None:
        """Targets $400/$600; holdings $420/$580. A 5% tolerance allows $20 on META
        ($400 * 5%) and $30 on AAPL, so nothing trades."""
        p = portfolio(holdings={"META": "4.2", "AAPL": "2.9"}, allocation={"META": 40, "AAPL": 60})
        config = RebalanceConfig(drift_tolerance_pct=Decimal("5"))
        plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW, config=config)
        assert plan.orders == []
        assert {s.reason for s in plan.skipped} == {SkipReason.BELOW_DRIFT_TOLERANCE}

    def test_drift_beyond_tolerance_trades(self) -> None:
        """Holdings $430/$560 (total $990): targets $396/$594, both diffs $34 exceed
        the 5% tolerance ($19.80 and $29.70)."""
        p = portfolio(holdings={"META": "4.3", "AAPL": "2.8"}, allocation={"META": 40, "AAPL": 60})
        config = RebalanceConfig(drift_tolerance_pct=Decimal("5"))
        plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW, config=config)
        assert orders_by_symbol(plan) == {
            "META": (SELL, Decimal("0.34"), Decimal("34.00")),
            "AAPL": (BUY, Decimal("0.17"), Decimal("34.00")),
        }

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"min_trade_amount": Decimal("-1")},
            {"drift_tolerance_pct": Decimal("-1")},
            {"max_price_age": timedelta(0)},
        ],
    )
    def test_invalid_config(self, kwargs: dict[str, object]) -> None:
        with pytest.raises(ValueError):  # noqa: PT011
            RebalanceConfig(**kwargs)  # type: ignore[arg-type]


class TestModes:
    def test_invest_only_never_sells(self) -> None:
        p = portfolio(
            holdings={"META": 6, "AAPL": 2, "TSLA": 1}, cash=50, allocation={"META": 40, "AAPL": 60}
        )
        plan = p.rebalance(
            snapshots({"META": 100, "AAPL": 200, "TSLA": 10}), now=NOW, mode=INVEST_ONLY
        )
        assert all(o.side is BUY for o in plan.orders)
        assert plan.mode is INVEST_ONLY
        assert_cash_invariant(plan)

    def test_invest_only_scales_buys_to_available_cash(self) -> None:
        """Base $1,100: targets META $440 / AAPL $660; both underweight against an
        overweight MSFT that cannot be sold. Only $100 cash -> scaled buys."""
        p = portfolio(holdings={"MSFT": 10}, cash=100, allocation={"META": 40, "AAPL": 60})
        plan = p.rebalance(
            snapshots({"META": 100, "AAPL": 200, "MSFT": 100}), now=NOW, mode=INVEST_ONLY
        )
        assert orders_by_symbol(plan) == {
            "META": (BUY, Decimal("0.4"), Decimal("40.00")),
            "AAPL": (BUY, Decimal("0.3"), Decimal("60.00")),
        }
        assert plan.unallocated_cash == usd(0)
        assert_cash_invariant(plan)

    def test_invest_only_whole_scales_with_floor_and_tops_up(self) -> None:
        p = portfolio(
            holdings={"MSFT": 10},
            cash=150,
            allocation={"META": 50, "AAPL": 50},
            share_mode=ShareMode.WHOLE,
        )
        plan = p.rebalance(
            snapshots({"META": 10, "AAPL": 100, "MSFT": 100}), now=NOW, mode=INVEST_ONLY
        )
        assert sum(o.amount.amount for o in plan.orders) <= 150
        assert all(o.quantity == o.quantity.to_integral_value() for o in plan.orders)
        assert plan.unallocated_cash.amount < 10
        assert_cash_invariant(plan)

    def test_invest_only_without_cash_warns_no_funds(self) -> None:
        p = portfolio(holdings={"MSFT": 10}, allocation={"META": 100})
        plan = p.rebalance(snapshots({"META": 100, "MSFT": 100}), now=NOW, mode=INVEST_ONLY)
        assert plan.orders == []
        assert [w.code for w in plan.warnings] == [WarningCode.NO_FUNDS]

    def test_scaled_buy_below_min_trade_is_skipped(self) -> None:
        p = portfolio(holdings={"MSFT": 10}, cash="1.50", allocation={"META": 90, "AAPL": 10})
        plan = p.rebalance(
            snapshots({"META": 100, "AAPL": 100, "MSFT": 100}), now=NOW, mode=INVEST_ONLY
        )
        assert [str(o.symbol) for o in plan.orders] == ["META"]
        assert [(s.symbol, s.reason) for s in plan.skipped] == [
            (sym("AAPL"), SkipReason.BELOW_MIN_TRADE)
        ]
        assert_cash_invariant(plan)

    def test_full_with_enough_new_money_does_not_sell(self) -> None:
        p = portfolio(holdings={"META": 6, "AAPL": 2}, allocation={"META": 40, "AAPL": 60})
        plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW, cash_to_invest=usd(1000))
        assert all(o.side is BUY for o in plan.orders)
        assert orders_by_symbol(plan) == {
            "META": (BUY, Decimal("2"), Decimal("200.00")),
            "AAPL": (BUY, Decimal("4"), Decimal("800.00")),
        }

    def test_invest_only_converges_after_applying_buys(self) -> None:
        p = portfolio(holdings={"MSFT": 10}, cash=100, allocation={"META": 40, "AAPL": 60})
        prices = snapshots({"META": 100, "AAPL": 200, "MSFT": 100})
        plan = p.rebalance(prices, now=NOW, mode=INVEST_ONLY)
        again = apply_plan(p, plan).rebalance(prices, now=NOW, mode=INVEST_ONLY)
        assert again.orders == []
