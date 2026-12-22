from collections.abc import Sequence
from typing import Protocol

from app.domain.asset import Asset
from app.domain.price_snapshot import PriceSnapshot
from app.domain.symbol import Symbol


class PriceProvider(Protocol):
    """Batch price port: one call per calculation, never one call per symbol (N+1).

    Symbols without a price are simply absent from the result; the domain then
    raises ``PriceUnavailableError`` instead of computing a partial plan.
    """

    def get_snapshots(self, assets: Sequence[Asset]) -> dict[Symbol, PriceSnapshot]: ...
