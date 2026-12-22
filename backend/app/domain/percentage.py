from dataclasses import dataclass
from decimal import Decimal

from app.domain.decimals import HUNDRED, ZERO, DecimalInput, quantize_percent, to_decimal
from app.domain.exceptions import InvalidAllocationError


@dataclass(frozen=True, slots=True, order=True)
class Percentage:
    """Percentage points: ``Percentage("40")`` means 40%. Range [0, 100], 4 decimals.

    Negative weights would mean short selling, which this module does not support.
    """

    value: Decimal

    def __init__(self, value: DecimalInput) -> None:
        number = to_decimal(value, InvalidAllocationError, "percentage")
        if number < ZERO or number > HUNDRED:
            raise InvalidAllocationError(f"Percentage must be between 0 and 100, got {number}")
        object.__setattr__(self, "value", quantize_percent(number))

    @property
    def is_zero(self) -> bool:
        return self.value == ZERO

    def __str__(self) -> str:
        return f"{self.value}%"
