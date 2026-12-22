from decimal import Decimal

import pytest

from app.domain.allocation import Allocation
from app.domain.exceptions import InvalidAllocationError, InvalidSymbolError
from app.domain.percentage import Percentage
from tests.unit.domain.builders import sym


def test_valid_allocation_exposes_targets() -> None:
    allocation = Allocation.from_pairs([("meta", "40"), ("AAPL", Percentage("60"))])
    assert allocation.targets[sym("META")] == Percentage("40")
    assert allocation.symbols == {sym("META"), sym("AAPL")}
    assert allocation.normalized_targets() == {sym("META"): Decimal("40"), sym("AAPL"): 60}


def test_zero_percent_is_valid_and_not_positive() -> None:
    allocation = Allocation.from_pairs([("META", "0"), ("AAPL", "100")])
    assert allocation.positive_symbols == {sym("AAPL")}


@pytest.mark.parametrize(
    "pairs",
    [
        [("META", "40"), ("AAPL", "50")],
        [("META", "60"), ("AAPL", "60")],
        [("META", "99.9998"), ("AAPL", "0")],
    ],
)
def test_sum_outside_tolerance_is_rejected(pairs: list[tuple[str, str]]) -> None:
    with pytest.raises(InvalidAllocationError, match="sum to 100"):
        Allocation.from_pairs(pairs)


def test_sum_inside_tolerance_is_normalized() -> None:
    allocation = Allocation.from_pairs([("A", "33.3333"), ("B", "33.3333"), ("C", "33.3333")])
    targets = allocation.normalized_targets()
    assert abs(sum(targets.values()) - Decimal("100")) < Decimal("1e-20")
    assert targets[sym("A")] == targets[sym("B")] == targets[sym("C")]


def test_empty_allocation_is_invalid() -> None:
    with pytest.raises(InvalidAllocationError):
        Allocation.from_pairs([])


def test_duplicated_symbols_are_rejected_even_after_normalization() -> None:
    with pytest.raises(InvalidAllocationError, match="Duplicated"):
        Allocation.from_pairs([("aapl", "50"), ("AAPL", "50")])


def test_negative_percentage_is_rejected() -> None:
    with pytest.raises(InvalidAllocationError):
        Allocation.from_pairs([("META", "-10"), ("AAPL", "110")])


def test_invalid_symbol_is_rejected() -> None:
    with pytest.raises(InvalidSymbolError):
        Allocation.from_pairs([("NOT VALID", "100")])
