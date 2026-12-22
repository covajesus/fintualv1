from collections.abc import Mapping, Sequence
from decimal import Decimal

from app.application.ports.clock import Clock
from app.domain.asset import Asset
from app.domain.price_snapshot import PriceSnapshot
from app.domain.symbol import Symbol

DEMO_PRICES: Mapping[str, Decimal] = {
    "AAPL": Decimal("200.00"),
    "META": Decimal("350.00"),
    "MSFT": Decimal("400.00"),
    "GOOGL": Decimal("150.00"),
    "NVDA": Decimal("120.00"),
    "TSLA": Decimal("250.00"),
}


class InMemoryPriceProvider:
    """Deterministic demo prices, stamped with ``clock.now()`` so they are never stale.

    Demo simplification: the same nominal price is quoted in the asset's own
    currency, so EUR/GBP portfolios also work without an FX service.
    """

    def __init__(self, clock: Clock, prices: Mapping[str, Decimal] = DEMO_PRICES) -> None:
        self._clock = clock
        self._prices = {Symbol(s): Decimal(p) for s, p in prices.items()}

    def get_snapshots(self, assets: Sequence[Asset]) -> dict[Symbol, PriceSnapshot]:
        observed_at = self._clock.now()
        return {
            asset.symbol: PriceSnapshot(
                asset.symbol, self._prices[asset.symbol], asset.currency, observed_at
            )
            for asset in assets
            if asset.symbol in self._prices
        }
