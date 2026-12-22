from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.domain.decimals import ZERO, DecimalInput, quantize_cents, to_decimal
from app.domain.exceptions import InvalidAmountError, MixedCurrencyError, UnsupportedCurrencyError

SUPPORTED_CURRENCIES = frozenset({"USD", "EUR", "GBP"})


def normalize_currency(currency: object) -> str:
    """v1 only supports two-decimal currencies, so cents quantization is always right."""
    if not isinstance(currency, str):
        raise UnsupportedCurrencyError("Currency must be a string")
    normalized = currency.strip().upper()
    if normalized not in SUPPORTED_CURRENCIES:
        supported = ", ".join(sorted(SUPPORTED_CURRENCIES))
        raise UnsupportedCurrencyError(f"Unsupported currency {currency!r}; supported: {supported}")
    return normalized


@dataclass(frozen=True, slots=True)
class Money:
    """Immutable amount in a currency, always quantized to cents with ROUND_HALF_UP.

    ``Money`` may be negative because signed differences (e.g. a skipped sell) are
    meaningful; non-negativity of cash and deposits is a rule of the aggregate.
    """

    amount: Decimal
    currency: str

    def __init__(self, amount: DecimalInput, currency: str) -> None:
        object.__setattr__(
            self, "amount", quantize_cents(to_decimal(amount, InvalidAmountError, "amount"))
        )
        object.__setattr__(self, "currency", normalize_currency(currency))

    @classmethod
    def zero(cls, currency: str) -> Money:
        return cls(ZERO, currency)

    def _check_same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise MixedCurrencyError(
                f"Cannot combine {self.currency} with {other.currency} amounts"
            )

    def __add__(self, other: Money) -> Money:
        self._check_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: Money) -> Money:
        self._check_same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def __lt__(self, other: Money) -> bool:
        self._check_same_currency(other)
        return self.amount < other.amount

    def __le__(self, other: Money) -> bool:
        self._check_same_currency(other)
        return self.amount <= other.amount

    def __gt__(self, other: Money) -> bool:
        self._check_same_currency(other)
        return self.amount > other.amount

    def __ge__(self, other: Money) -> bool:
        self._check_same_currency(other)
        return self.amount >= other.amount

    @property
    def is_zero(self) -> bool:
        return self.amount == ZERO

    @property
    def is_negative(self) -> bool:
        return self.amount < ZERO

    @property
    def is_positive(self) -> bool:
        return self.amount > ZERO

    def __str__(self) -> str:
        return f"{self.amount} {self.currency}"
