"""FRACTIONAL (amount rules) vs WHOLE (floored quantity rules)."""

from decimal import Decimal

import pytest

from app.domain.exceptions import InvalidQuantityError
from app.domain.rebalance_plan import OrderSide, ShareMode, SkipReason, WarningCode
from tests.unit.domain.builders import (
    NOW,
    apply_plan,
    assert_cash_invariant,
    orders_by_symbol,
    portfolio,
    snapshots,
    stock,
    sym,
    usd,
)

BUY, SELL = OrderSide.BUY, OrderSide.SELL
PRICES = {"META": 350, "AAPL": 200}
ALLOCATION = {"META": 40, "AAPL": 60}


def test_fractional_reaches_the_exact_target_amounts() -> None:
    plan = portfolio(cash=1000, allocation=ALLOCATION).rebalance(snapshots(PRICES), now=NOW)
    assert orders_by_symbol(plan) == {
        "META": (BUY, Decimal("1.14285714"), Decimal("400.00")),
        "AAPL": (BUY, Decimal("3"), Decimal("600.00")),
    }
    assert plan.unallocated_cash == usd(0)
    assert_cash_invariant(plan)


def test_whole_floors_target_shares_and_keeps_residual_cash() -> None:
    p = portfolio(cash=1000, allocation=ALLOCATION, share_mode=ShareMode.WHOLE)
    plan = p.rebalance(snapshots(PRICES), now=NOW)
    assert orders_by_symbol(plan) == {
        "META": (BUY, Decimal("1"), Decimal("350.00")),
        "AAPL": (BUY, Decimal("3"), Decimal("600.00")),
    }
    assert plan.unallocated_cash == usd(50)
    assert_cash_invariant(plan)

    second = apply_plan(p, plan).rebalance(snapshots(PRICES), now=NOW)
    assert second.orders == []
    assert [(s.symbol, s.reason) for s in second.skipped] == [
        (sym("META"), SkipReason.BELOW_ONE_SHARE)
    ]


def test_whole_target_below_one_share_produces_no_order_and_a_warning() -> None:
    p = portfolio(cash=100, allocation=ALLOCATION, share_mode=ShareMode.WHOLE)
    plan = p.rebalance(snapshots({"META": 600, "AAPL": 20}), now=NOW)
    assert orders_by_symbol(plan) == {"AAPL": (BUY, Decimal("3"), Decimal("60.00"))}
    assert [(w.code, w.symbol) for w in plan.warnings] == [
        (WarningCode.BELOW_ONE_SHARE, sym("META"))
    ]
    assert [(s.symbol, s.reason, s.diff_amount) for s in plan.skipped] == [
        (sym("META"), SkipReason.BELOW_ONE_SHARE, usd(40))
    ]
    assert plan.unallocated_cash == usd(40)


def test_fractional_buys_a_slice_of_an_expensive_stock() -> None:
    plan = portfolio(cash=100, allocation={"META": 100}).rebalance(
        snapshots({"META": 600}), now=NOW
    )
    assert orders_by_symbol(plan) == {"META": (BUY, Decimal("0.16666667"), Decimal("100.00"))}


def test_whole_overweight_sell_can_exceed_the_money_diff() -> None:
    """Target META $400 at $300/share -> floor = 1 share. Holding 3 means selling 2
    ($600) although the money diff is only $500: the floor rules."""
    p = portfolio(
        holdings={"META": 3, "AAPL": 1}, allocation=ALLOCATION, share_mode=ShareMode.WHOLE
    )
    plan = p.rebalance(snapshots({"META": 300, "AAPL": 100}), now=NOW)
    meta = next(o for o in plan.orders if o.symbol == sym("META"))
    assert (meta.side, meta.quantity, meta.amount) == (SELL, Decimal("2"), usd(600))
    assert_cash_invariant(plan)


def test_whole_mode_rejects_fractional_holdings() -> None:
    p = portfolio(allocation=ALLOCATION, share_mode=ShareMode.WHOLE)
    with pytest.raises(InvalidQuantityError):
        p.upsert_holding(stock("META"), "0.1")


def test_whole_positions_end_within_one_share_of_the_fractional_target() -> None:
    p = portfolio(
        cash="12345.67", allocation={"META": 37, "AAPL": 41, "MSFT": 22}, share_mode=ShareMode.WHOLE
    )
    prices = {"META": "351.27", "AAPL": "197.03", "MSFT": "415.55"}
    plan = p.rebalance(snapshots(prices), now=NOW)
    after = apply_plan(p, plan)
    base = Decimal("12345.67")
    for symbol, pct in {"META": 37, "AAPL": 41, "MSFT": 22}.items():
        theoretical = base * pct / 100 / Decimal(prices[symbol])
        held = after.quantity_of(sym(symbol))
        assert held <= theoretical < held + 1
    assert_cash_invariant(plan)


def test_fractional_cent_residual_is_absorbed_by_the_largest_order() -> None:
    """$100 split in three: each target rounds to $33.33 (total $99.99). The cent
    goes to the largest order so the plan is fully invested and exact."""
    p = portfolio(cash=100, allocation={"A": "33.3333", "B": "33.3333", "C": "33.3334"})
    plan = p.rebalance(snapshots({"A": 10, "B": 10, "C": 10}), now=NOW)
    amounts = sorted(o.amount.amount for o in plan.orders)
    assert amounts == [Decimal("33.33"), Decimal("33.33"), Decimal("33.34")]
    assert plan.unallocated_cash == usd(0)
    assert_cash_invariant(plan)


def test_fractional_residual_never_overspends() -> None:
    """Targets 50.005 + 50.005 round up to $100.02 > $100.01 available."""
    p = portfolio(cash="100.01", allocation={"A": 50, "B": 50})
    plan = p.rebalance(snapshots({"A": 7, "B": 7}), now=NOW)
    assert sum(o.amount.amount for o in plan.orders) == Decimal("100.01")
    assert plan.unallocated_cash == usd(0)
    assert_cash_invariant(plan)
