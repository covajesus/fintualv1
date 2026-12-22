from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.errors import PortfolioNotFoundError
from app.domain.portfolio import Portfolio
from app.infrastructure.persistence.mappers import apply_to_model, to_domain
from app.infrastructure.persistence.models import PortfolioModel


class SqlAlchemyPortfolioRepository:
    """Holdings and allocations load with ``selectin``: 3 queries total, never N+1."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, portfolio_id: str) -> Portfolio | None:
        model = self._session.get(PortfolioModel, portfolio_id)
        return to_domain(model) if model else None

    def list(self) -> list[Portfolio]:
        stmt = select(PortfolioModel).order_by(PortfolioModel.created_at, PortfolioModel.id)
        return [to_domain(model) for model in self._session.scalars(stmt)]

    def add(self, portfolio: Portfolio) -> None:
        model = PortfolioModel()
        apply_to_model(portfolio, model)
        self._session.add(model)

    def save(self, portfolio: Portfolio) -> None:
        model = self._session.get(PortfolioModel, portfolio.id)
        if model is None:
            raise PortfolioNotFoundError(portfolio.id)
        apply_to_model(portfolio, model)
