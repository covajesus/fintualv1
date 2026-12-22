from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from app.application.ports.unit_of_work import UnitOfWork
from app.application.use_cases._loading import load_portfolio
from app.domain.allocation import Allocation
from app.domain.portfolio import Portfolio


@dataclass(frozen=True, slots=True)
class SetAllocationCommand:
    portfolio_id: str
    allocations: Sequence[tuple[str, Decimal]]


class SetAllocation:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(self, command: SetAllocationCommand) -> Portfolio:
        allocation = Allocation.from_pairs(command.allocations)
        with self._uow as uow:
            portfolio = load_portfolio(uow, command.portfolio_id)
            portfolio.set_allocation(allocation)
            uow.portfolios.save(portfolio)
            uow.commit()
        return portfolio
