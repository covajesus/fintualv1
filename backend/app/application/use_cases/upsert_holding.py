from dataclasses import dataclass
from decimal import Decimal

from app.application.ports.unit_of_work import UnitOfWork
from app.application.use_cases._loading import load_portfolio
from app.domain.portfolio import Portfolio
from app.domain.stock import Stock
from app.domain.symbol import Symbol


@dataclass(frozen=True, slots=True)
class UpsertHoldingCommand:
    portfolio_id: str
    symbol: str
    quantity: Decimal
    currency: str


class UpsertHolding:
    """Set the absolute quantity of a position (demo / initial positions)."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(self, command: UpsertHoldingCommand) -> Portfolio:
        stock = Stock(Symbol(command.symbol), command.currency)
        with self._uow as uow:
            portfolio = load_portfolio(uow, command.portfolio_id)
            portfolio.upsert_holding(stock, command.quantity)
            uow.portfolios.save(portfolio)
            uow.commit()
        return portfolio
