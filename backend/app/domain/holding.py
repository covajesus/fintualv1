from dataclasses import dataclass
from decimal import Decimal

from app.domain.asset import Asset
from app.domain.decimals import QUANTITY_STEP, ZERO, DecimalInput, to_decimal
from app.domain.exceptions import InvalidQuantityError


def parse_quantity(value: DecimalInput) -> Decimal:
    quantity = to_decimal(value, InvalidQuantityError, "quantity")
    if quantity < ZERO:
        raise InvalidQuantityError(f"Quantity cannot be negative, got {quantity}")
    if quantity != quantity.quantize(QUANTITY_STEP):
        raise InvalidQuantityError(f"Quantity supports at most 8 decimals, got {quantity}")
    return quantity


@dataclass(frozen=True, slots=True)
class Holding:
    """A position: how many units of an asset the portfolio owns.

    A zero quantity is accepted here but the portfolio treats it as "no position".
    Integer-only validation for WHOLE portfolios lives in the aggregate, which
    knows the share mode.
    """

    asset: Asset
    quantity: Decimal

    def __init__(self, asset: Asset, quantity: DecimalInput) -> None:
        object.__setattr__(self, "asset", asset)
        object.__setattr__(self, "quantity", parse_quantity(quantity))

    @property
    def is_empty(self) -> bool:
        return self.quantity == ZERO
