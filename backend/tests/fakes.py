"""In-memory test doubles for the application ports."""

import copy
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import TracebackType
from typing import Self

from app.domain.asset import Asset
from app.domain.portfolio import Portfolio
from app.domain.price_snapshot import PriceSnapshot
from app.domain.symbol import Symbol

FIXED_NOW = datetime(2026, 12, 21, 15, 0, tzinfo=UTC)


class FixedClock:
    def __init__(self, now: datetime = FIXED_NOW) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now


class InMemoryPortfolioRepository:
    def __init__(self) -> None:
        self.committed: dict[str, Portfolio] = {}
        self.pending: dict[str, Portfolio] = {}

    def get(self, portfolio_id: str) -> Portfolio | None:
        found = self.pending.get(portfolio_id) or self.committed.get(portfolio_id)
        return copy.deepcopy(found) if found else None

    def list(self) -> list[Portfolio]:
        return [copy.deepcopy(p) for p in self.committed.values()]

    def add(self, portfolio: Portfolio) -> None:
        self.pending[portfolio.id] = copy.deepcopy(portfolio)

    def save(self, portfolio: Portfolio) -> None:
        self.pending[portfolio.id] = copy.deepcopy(portfolio)


class FakeUnitOfWork:
    def __init__(self, repository: InMemoryPortfolioRepository | None = None) -> None:
        self.portfolios = repository or InMemoryPortfolioRepository()
        self.commits = 0

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.rollback()

    def commit(self) -> None:
        self.portfolios.committed.update(self.portfolios.pending)
        self.portfolios.pending.clear()
        self.commits += 1

    def rollback(self) -> None:
        self.portfolios.pending.clear()


class StaticPriceProvider:
    """Returns fixed snapshots (optionally stale/future/zero) and counts calls."""

    def __init__(
        self,
        prices: Mapping[str, str | Decimal],
        *,
        clock: FixedClock | None = None,
        age: timedelta = timedelta(minutes=1),
        currency: str = "USD",
    ) -> None:
        self._prices = {Symbol(s): str(p) for s, p in prices.items()}
        self._observed_at = (clock or FixedClock()).now() - age
        self._currency = currency
        self.calls: list[list[Symbol]] = []

    def get_snapshots(self, assets: Sequence[Asset]) -> dict[Symbol, PriceSnapshot]:
        self.calls.append([a.symbol for a in assets])
        return {
            a.symbol: PriceSnapshot(
                a.symbol, Decimal(self._prices[a.symbol]), self._currency, self._observed_at
            )
            for a in assets
            if a.symbol in self._prices
        }
