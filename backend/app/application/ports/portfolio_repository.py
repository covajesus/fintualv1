from typing import Protocol

from app.domain.portfolio import Portfolio


class PortfolioRepository(Protocol):
    """Collection-like access to Portfolio aggregates (holdings + allocation included)."""

    def get(self, portfolio_id: str) -> Portfolio | None: ...

    def list(self) -> list[Portfolio]: ...

    def add(self, portfolio: Portfolio) -> None: ...

    def save(self, portfolio: Portfolio) -> None: ...
