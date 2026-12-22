"""Small builders that keep domain tests readable as business examples."""

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.domain.allocation import Allocation
from app.domain.holding import Holding
from app.domain.money import Money
from app.domain.portfolio import Portfolio
from app.domain.price_snapshot import PriceSnapshot
from app.domain.rebalance_plan import OrderSide, RebalancePlan, ShareMode
from app.domain.stock import Stock
from app.domain.symbol import Symbol

NOW = datetime(2026, 12, 21, 15, 0, tzinfo=UTC)


def usd(amount: str | int | Decimal) -> Money:
    return Money(Decimal(str(amount)), "USD")


def sym(value: str) -> Symbol:
    return Symbol(value)


def stock(symbol: str, currency: str = "USD") -> Stock:
    return Stock(Symbol(symbol), currency)


def snapshot(
    symbol: str,
    price: str | int | Decimal,
    *,
    age: timedelta = timedelta(minutes=1),
    currency: str = "USD",
) -> PriceSnapshot:
    return PriceSnapshot(Symbol(symbol), Decimal(str(price)), currency, NOW - age)


def snapshots(prices: Mapping[str, str | int | Decimal]) -> dict[Symbol, PriceSnapshot]:
    return {Symbol(s): snapshot(s, p) for s, p in prices.items()}


def portfolio(
    *,
    holdings: Mapping[str, str | int | Decimal] | None = None,
    cash: str | int = 0,
    allocation: Mapping[str, str | int] | None = None,
    share_mode: ShareMode = ShareMode.FRACTIONAL,
) -> Portfolio:
    return Portfolio(
        id="p-1",
        name="Growth",
        currency="USD",
        share_mode=share_mode,
        cash=usd(cash),
        holdings=[Holding(stock(s), Decimal(str(q))) for s, q in (holdings or {}).items()],
        allocation=Allocation.from_pairs(allocation.items()) if allocation else None,
    )


def apply_plan(source: Portfolio, plan: RebalancePlan) -> Portfolio:
    """Hypothetically execute ``plan`` at its snapshot prices."""
    quantities = {s: h.quantity for s, h in source.holdings.items()}
    for order in plan.orders:
        signed = order.quantity if order.side is OrderSide.BUY else -order.quantity
        quantities[order.symbol] = quantities.get(order.symbol, Decimal(0)) + signed
    return Portfolio(
        id=source.id,
        name=source.name,
        currency=source.currency,
        share_mode=source.share_mode,
        cash=plan.unallocated_cash,
        holdings=[Holding(Stock(s, source.currency), q) for s, q in quantities.items()],
        allocation=source.allocation,
        allocation_version=source.allocation_version,
    )


def assert_cash_invariant(plan: RebalancePlan) -> None:
    buys = plan.total(OrderSide.BUY).amount
    sells = plan.total(OrderSide.SELL).amount
    expected = plan.cash_before.amount + plan.cash_to_invest.amount + sells - buys
    assert plan.unallocated_cash.amount == expected
    assert buys - sells == plan.cash_to_invest.amount - (
        plan.unallocated_cash.amount - plan.cash_before.amount
    )
    assert plan.unallocated_cash.amount >= 0


def orders_by_symbol(plan: RebalancePlan) -> dict[str, tuple[OrderSide, Decimal, Decimal]]:
    return {str(o.symbol): (o.side, o.quantity, o.amount.amount) for o in plan.orders}
