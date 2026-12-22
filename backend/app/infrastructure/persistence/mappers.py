"""Persistence model <-> domain aggregate translation."""

from collections.abc import Callable
from decimal import Decimal

from app.domain.allocation import Allocation
from app.domain.holding import Holding
from app.domain.money import Money
from app.domain.portfolio import Portfolio
from app.domain.rebalance_plan import ShareMode
from app.domain.stock import Stock
from app.domain.symbol import Symbol
from app.infrastructure.persistence.models import AllocationModel, HoldingModel, PortfolioModel


def to_domain(model: PortfolioModel) -> Portfolio:
    allocation = (
        Allocation.from_pairs((row.symbol, row.percentage) for row in model.allocations)
        if model.allocations
        else None
    )
    return Portfolio(
        id=model.id,
        name=model.name,
        currency=model.currency,
        share_mode=ShareMode(model.share_mode),
        cash=Money(model.cash, model.currency),
        holdings=[
            Holding(Stock(Symbol(row.symbol), model.currency), row.quantity)
            for row in model.holdings
        ],
        allocation=allocation,
        allocation_version=model.allocation_version,
    )


def apply_to_model(portfolio: Portfolio, model: PortfolioModel) -> None:
    model.id = portfolio.id
    model.name = portfolio.name
    model.currency = portfolio.currency
    model.share_mode = portfolio.share_mode.value
    model.cash = portfolio.cash.amount
    model.allocation_version = portfolio.allocation_version
    _sync_rows(
        model.holdings,
        {str(s): h.quantity for s, h in portfolio.holdings.items()},
        lambda symbol, quantity: HoldingModel(
            symbol=symbol, asset_class="STOCK", quantity=quantity
        ),
        "quantity",
    )
    targets = portfolio.allocation.targets if portfolio.allocation else {}
    _sync_rows(
        model.allocations,
        {str(s): pct.value for s, pct in targets.items()},
        lambda symbol, pct: AllocationModel(symbol=symbol, percentage=pct),
        "percentage",
    )


def _sync_rows[Row: (HoldingModel, AllocationModel)](
    rows: list[Row],
    desired: dict[str, Decimal],
    create: Callable[[str, Decimal], Row],
    field: str,
) -> None:
    """Update rows in place by symbol, so unique (portfolio_id, symbol) never clashes."""
    existing = {row.symbol: row for row in rows}
    for symbol, row in existing.items():
        if symbol not in desired:
            rows.remove(row)
    for symbol, value in desired.items():
        if symbol in existing:
            setattr(existing[symbol], field, value)
        else:
            rows.append(create(symbol, value))
