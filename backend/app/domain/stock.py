from dataclasses import dataclass
from decimal import Decimal

from app.domain.money import Money, normalize_currency
from app.domain.price_snapshot import PriceSnapshot
from app.domain.symbol import Symbol


@dataclass(frozen=True, slots=True)
class Stock:
    """A listed stock. Immutable and price-free: prices arrive as snapshots."""

    symbol: Symbol
    currency: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "currency", normalize_currency(self.currency))

    @property
    def asset_class(self) -> str:
        return "STOCK"

    def current_price(self, snapshot: PriceSnapshot) -> Decimal:
        """The challenge's "Current Price" method: last available price for this stock."""
        return snapshot.price_for(self.symbol, self.currency)

    def value(self, quantity: Decimal, snapshot: PriceSnapshot) -> Money:
        return Money(quantity * self.current_price(snapshot), self.currency)
