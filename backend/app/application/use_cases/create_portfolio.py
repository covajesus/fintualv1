from collections.abc import Callable
from dataclasses import dataclass
from uuid import uuid4

from app.application.ports.unit_of_work import UnitOfWork
from app.domain.portfolio import Portfolio
from app.domain.rebalance_plan import ShareMode


@dataclass(frozen=True, slots=True)
class CreatePortfolioCommand:
    name: str
    currency: str
    share_mode: ShareMode = ShareMode.FRACTIONAL


class CreatePortfolio:
    def __init__(self, uow: UnitOfWork, id_factory: Callable[[], str] = lambda: str(uuid4())):
        self._uow = uow
        self._id_factory = id_factory

    def execute(self, command: CreatePortfolioCommand) -> Portfolio:
        portfolio = Portfolio(
            id=self._id_factory(),
            name=command.name,
            currency=command.currency,
            share_mode=command.share_mode,
        )
        with self._uow as uow:
            uow.portfolios.add(portfolio)
            uow.commit()
        return portfolio
