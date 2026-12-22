"""Core rebalancing behaviour, written as the business examples of the challenge."""

from datetime import timedelta
from decimal import Decimal

from app.domain.allocation import Allocation
from app.domain.rebalance_plan import OrderReason, OrderSide, RebalanceMode, ShareMode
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


def test_classic_example_sells_meta_and_buys_aapl() -> None:
    """META $100, AAPL $200; 6 META ($600) + 2 AAPL ($400) = $1,000; target 40/60."""
    p = portfolio(holdings={"META": 6, "AAPL": 2}, allocation={"META": 40, "AAPL": 60})
    plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW)

    assert orders_by_symbol(plan) == {
        "META": (SELL, Decimal("2"), Decimal("200.00")),
        "AAPL": (BUY, Decimal("1"), Decimal("200.00")),
    }
    meta, aapl = plan.orders
    assert meta.reason is OrderReason.OVERWEIGHT
    assert (meta.current_weight_pct, meta.target_weight_pct) == (Decimal("60"), Decimal("40"))
    assert aapl.reason is OrderReason.UNDERWEIGHT
    assert plan.unallocated_cash == usd(0)
    assert_cash_invariant(plan)


def test_classic_example_matches_in_whole_mode() -> None:
    p = portfolio(
        holdings={"META": 6, "AAPL": 2},
        allocation={"META": 40, "AAPL": 60},
        share_mode=ShareMode.WHOLE,
    )
    plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW)
    assert orders_by_symbol(plan) == {
        "META": (SELL, Decimal("2"), Decimal("200.00")),
        "AAPL": (BUY, Decimal("1"), Decimal("200.00")),
    }


def test_plan_metadata() -> None:
    p = portfolio(holdings={"META": 6, "AAPL": 2}, cash=5, allocation={"META": 40, "AAPL": 60})
    plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW)
    assert plan.mode is RebalanceMode.FULL
    assert plan.share_mode is ShareMode.FRACTIONAL
    assert plan.currency == "USD"
    assert plan.cash_before == usd(5)
    assert plan.cash_to_invest == usd(0)
    assert plan.calculated_at == NOW
    assert plan.expires_at == NOW + timedelta(minutes=15)


def test_rebalance_does_not_mutate_the_portfolio() -> None:
    p = portfolio(holdings={"META": 6, "AAPL": 2}, cash=7, allocation={"META": 40, "AAPL": 60})
    p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW, cash_to_invest=usd(50))
    assert p.cash == usd(7)
    assert p.quantity_of(sym("META")) == 6
    assert p.quantity_of(sym("AAPL")) == 2


def test_already_balanced_portfolio_has_no_orders() -> None:
    p = portfolio(holdings={"META": 4, "AAPL": 3}, allocation={"META": 40, "AAPL": 60})
    plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW)
    assert plan.orders == []
    assert plan.skipped == []
    assert plan.warnings == []


def test_holding_outside_allocation_is_sold_completely() -> None:
    p = portfolio(
        holdings={"META": 4, "AAPL": 3, "TSLA": "0.5"}, allocation={"META": 40, "AAPL": 60}
    )
    plan = p.rebalance(snapshots({"META": 100, "AAPL": 200, "TSLA": 300}), now=NOW)
    tsla = next(o for o in plan.orders if o.symbol == sym("TSLA"))
    assert (tsla.side, tsla.quantity, tsla.amount) == (SELL, Decimal("0.5"), usd(150))
    assert tsla.reason is OrderReason.EXIT_POSITION
    assert tsla.target_weight_pct == 0
    assert_cash_invariant(plan)


def test_zero_percent_allocation_with_position_is_sold_completely() -> None:
    p = portfolio(holdings={"META": 2, "AAPL": 4}, allocation={"META": 0, "AAPL": 100})
    plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW)
    assert orders_by_symbol(plan) == {
        "META": (SELL, Decimal("2"), Decimal("200.00")),
        "AAPL": (BUY, Decimal("1"), Decimal("200.00")),
    }
    assert plan.orders[0].reason is OrderReason.EXIT_POSITION


def test_allocated_symbol_not_held_is_bought_as_new_position() -> None:
    p = portfolio(holdings={"AAPL": 5}, allocation={"META": 40, "AAPL": 60})
    plan = p.rebalance(snapshots({"META": 100, "AAPL": 200}), now=NOW)
    meta = next(o for o in plan.orders if o.symbol == sym("META"))
    assert (meta.side, meta.amount, meta.reason) == (BUY, usd(400), OrderReason.NEW_POSITION)


def test_price_drop_buys_more_of_the_fallen_stock_funded_by_the_overweight() -> None:
    """Balanced 40/60 portfolio; META falls 50% (still > 0): buy META, sell AAPL."""
    p = portfolio(holdings={"META": 4, "AAPL": 3}, allocation={"META": 40, "AAPL": 60})
    plan = p.rebalance(snapshots({"META": 50, "AAPL": 200}), now=NOW)
    # Total $800 -> targets META $320 (holds $200), AAPL $480 (holds $600).
    assert orders_by_symbol(plan) == {
        "AAPL": (SELL, Decimal("0.6"), Decimal("120.00")),
        "META": (BUY, Decimal("2.4"), Decimal("120.00")),
    }
    assert plan.warnings == []
    assert_cash_invariant(plan)


def test_orders_are_sells_first_then_buys_each_sorted_by_symbol() -> None:
    p = portfolio(holdings={"ZZZ": 10, "AAA": 10}, allocation={"MMM": 50, "BBB": 50})
    plan = p.rebalance(snapshots({"AAA": 10, "BBB": 10, "MMM": 10, "ZZZ": 10}), now=NOW)
    assert [(o.side, str(o.symbol)) for o in plan.orders] == [
        (SELL, "AAA"),
        (SELL, "ZZZ"),
        (BUY, "BBB"),
        (BUY, "MMM"),
    ]


def test_changing_allocation_recalculates_from_scratch() -> None:
    p = portfolio(holdings={"META": 4, "AAPL": 3}, allocation={"META": 40, "AAPL": 60})
    prices = snapshots({"META": 100, "AAPL": 200, "MSFT": 500})
    assert p.rebalance(prices, now=NOW).orders == []

    p.set_allocation(Allocation.from_pairs([("AAPL", "50"), ("MSFT", "50")]))
    assert p.allocation_version == 1
    plan = p.rebalance(prices, now=NOW)
    assert orders_by_symbol(plan) == {
        "META": (SELL, Decimal("4"), Decimal("400.00")),
        "AAPL": (SELL, Decimal("0.5"), Decimal("100.00")),
        "MSFT": (BUY, Decimal("1"), Decimal("500.00")),
    }
    assert apply_plan(p, plan).rebalance(prices, now=NOW).orders == []


def test_sells_never_exceed_the_position() -> None:
    p = portfolio(holdings={"META": "0.33333333", "AAPL": 1}, allocation={"AAPL": 100})
    plan = p.rebalance(snapshots({"META": "3.33", "AAPL": 200}), now=NOW)
    meta = next(o for o in plan.orders if o.symbol == sym("META"))
    assert meta.quantity == Decimal("0.33333333")
