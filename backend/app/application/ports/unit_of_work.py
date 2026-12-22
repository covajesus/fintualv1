from types import TracebackType
from typing import Protocol, Self

from app.application.ports.portfolio_repository import PortfolioRepository


class UnitOfWork(Protocol):
    """Transaction boundary. Leaving the context without ``commit()`` rolls back."""

    @property
    def portfolios(self) -> PortfolioRepository: ...

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...
