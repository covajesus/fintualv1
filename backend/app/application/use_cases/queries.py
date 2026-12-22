from app.application.ports.unit_of_work import UnitOfWork
from app.application.use_cases._loading import load_portfolio
from app.domain.portfolio import Portfolio


class GetPortfolio:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(self, portfolio_id: str) -> Portfolio:
        with self._uow as uow:
            return load_portfolio(uow, portfolio_id)


class ListPortfolios:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(self) -> list[Portfolio]:
        with self._uow as uow:
            return uow.portfolios.list()
