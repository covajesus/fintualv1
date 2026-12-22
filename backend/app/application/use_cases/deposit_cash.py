from dataclasses import dataclass
from decimal import Decimal

from app.application.ports.unit_of_work import UnitOfWork
from app.application.use_cases._loading import load_portfolio
from app.domain.money import Money
from app.domain.portfolio import Portfolio


@dataclass(frozen=True, slots=True)
class DepositCashCommand:
    portfolio_id: str
    amount: Decimal
    currency: str


class DepositCash:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(self, command: DepositCashCommand) -> Portfolio:
        amount = Money(command.amount, command.currency)
        with self._uow as uow:
            portfolio = load_portfolio(uow, command.portfolio_id)
            portfolio.deposit(amount)
            uow.portfolios.save(portfolio)
            uow.commit()
        return portfolio
