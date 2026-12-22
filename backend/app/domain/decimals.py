"""Decimal helpers shared by the value objects.

Money must never touch ``float``: binary floating point cannot represent values
such as 0.10 exactly, and those errors compound across orders. Every numeric
input is therefore converted through :func:`to_decimal`, which rejects floats,
NaN and infinities outright.
"""

from decimal import ROUND_DOWN, ROUND_FLOOR, ROUND_HALF_UP, Decimal, InvalidOperation

CENTS = Decimal("0.01")
QUANTITY_STEP = Decimal("0.00000001")
PERCENT_STEP = Decimal("0.0001")
HUNDRED = Decimal("100")
ZERO = Decimal("0")

DecimalInput = Decimal | int | str


def to_decimal(value: object, error: type[Exception], field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, Decimal | int | str):
        raise error(f"{field} must be a Decimal, int or decimal string, got {type(value).__name__}")
    try:
        result = Decimal(value.strip() if isinstance(value, str) else value)
    except InvalidOperation as exc:
        raise error(f"{field} is not a valid decimal: {value!r}") from exc
    if not result.is_finite():
        raise error(f"{field} must be a finite number")
    return result


def quantize_cents(value: Decimal) -> Decimal:
    return value.quantize(CENTS, rounding=ROUND_HALF_UP)


def quantize_cents_down(value: Decimal) -> Decimal:
    return value.quantize(CENTS, rounding=ROUND_DOWN)


def quantize_quantity(value: Decimal) -> Decimal:
    return value.quantize(QUANTITY_STEP, rounding=ROUND_HALF_UP)


def quantize_percent(value: Decimal) -> Decimal:
    return value.quantize(PERCENT_STEP, rounding=ROUND_HALF_UP)


def floor_to_integer(value: Decimal) -> Decimal:
    return value.to_integral_value(rounding=ROUND_FLOOR)
