from app.application.errors import PortfolioNotFoundError
from app.application.ports.unit_of_work import UnitOfWork
from app.domain.portfolio import Portfolio


def load_portfolio(uow: UnitOfWork, portfolio_id: str) -> Portfolio:
    portfolio = uow.portfolios.get(portfolio_id)
    if portfolio is None:
        raise PortfolioNotFoundError(portfolio_id)
    return portfolio
