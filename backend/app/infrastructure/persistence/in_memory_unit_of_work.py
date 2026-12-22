"""Process-local persistence adapter for demos and browser E2E runs.

Same contract as the MySQL adapter (Liskov): changes become visible only after
``commit()``. Aggregates are deep-copied in and out so callers can never mutate
stored state by accident. Data lives only while the process runs.
"""

import copy
import threading
from types import TracebackType
from typing import Self

from app.domain.portfolio import Portfolio


class InMemoryPortfolioStore:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.portfolios: dict[str, Portfolio] = {}


class InMemoryPortfolioRepository:
    def __init__(self, store: InMemoryPortfolioStore) -> None:
        self._store = store
        self.pending: dict[str, Portfolio] = {}

    def get(self, portfolio_id: str) -> Portfolio | None:
        found = self.pending.get(portfolio_id) or self._store.portfolios.get(portfolio_id)
        return copy.deepcopy(found) if found else None

    def list(self) -> list[Portfolio]:
        return [copy.deepcopy(p) for p in self._store.portfolios.values()]

    def add(self, portfolio: Portfolio) -> None:
        self.pending[portfolio.id] = copy.deepcopy(portfolio)

    def save(self, portfolio: Portfolio) -> None:
        self.pending[portfolio.id] = copy.deepcopy(portfolio)


class InMemoryUnitOfWork:
    def __init__(self, store: InMemoryPortfolioStore) -> None:
        self._store = store

    def __enter__(self) -> Self:
        self.portfolios = InMemoryPortfolioRepository(self._store)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.rollback()

    def commit(self) -> None:
        with self._store.lock:
            self._store.portfolios.update(self.portfolios.pending)
        self.portfolios.pending.clear()

    def rollback(self) -> None:
        self.portfolios.pending.clear()
