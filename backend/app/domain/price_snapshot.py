from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.domain.decimals import QUANTITY_STEP, ZERO, DecimalInput, to_decimal
from app.domain.exceptions import (
    InvalidPriceError,
    InvalidPriceSnapshotError,
    StalePriceError,
)
from app.domain.money import normalize_currency
from app.domain.symbol import Symbol


@dataclass(frozen=True, slots=True)
class PriceSnapshot:
    """Last available price of a symbol, observed at a precise UTC instant.

    Why a snapshot instead of a mutable ``price`` on ``Stock``: a price is a fact
    about the market at a moment, not a property of the stock. Passing immutable
    snapshots makes every calculation reproducible (same snapshots + same ``now``
    => same plan) and lets us reject stale data explicitly.

    A negative price is impossible for a stock (limited liability caps the loss
    at 100%), so it is treated as corrupt provider data. Zero is a valid fact
    (bankruptcy, suspension) handled by the rebalancing rules, not here.
    """

    symbol: Symbol
    price: Decimal
    currency: str
    observed_at: datetime

    def __init__(
        self, symbol: Symbol, price: DecimalInput, currency: str, observed_at: datetime
    ) -> None:
        number = to_decimal(price, InvalidPriceError, "price")
        if number < ZERO:
            raise InvalidPriceError(f"Negative price {number} for {symbol}: corrupt market data")
        if observed_at.tzinfo is None or observed_at.utcoffset() is None:
            raise InvalidPriceSnapshotError(f"Snapshot for {symbol} has a naive observed_at")
        object.__setattr__(self, "symbol", symbol)
        object.__setattr__(self, "price", number.quantize(QUANTITY_STEP, rounding=ROUND_HALF_UP))
        object.__setattr__(self, "currency", normalize_currency(currency))
        object.__setattr__(self, "observed_at", observed_at.astimezone(UTC))

    def price_for(self, symbol: Symbol, currency: str) -> Decimal:
        """Return the price after checking the snapshot really describes this asset."""
        if self.symbol != symbol:
            raise InvalidPriceSnapshotError(f"Snapshot for {self.symbol} cannot price {symbol}")
        if self.currency != currency:
            raise InvalidPriceSnapshotError(
                f"Snapshot for {symbol} is in {self.currency}, expected {currency}"
            )
        return self.price

    def ensure_fresh(self, now: datetime, max_age: timedelta) -> None:
        if self.observed_at > now:
            raise InvalidPriceSnapshotError(
                f"Snapshot for {self.symbol} is in the future ({self.observed_at.isoformat()})"
            )
        if now - self.observed_at > max_age:
            raise StalePriceError(
                f"Price for {self.symbol} observed at {self.observed_at.isoformat()} "
                f"is older than {max_age}"
            )
