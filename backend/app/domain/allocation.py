from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType

from app.domain.decimals import HUNDRED, ZERO, DecimalInput
from app.domain.exceptions import InvalidAllocationError
from app.domain.percentage import Percentage
from app.domain.symbol import Symbol

SUM_TOLERANCE = Decimal("0.0001")


@dataclass(frozen=True, slots=True)
class Allocation:
    """Target distribution of the portfolio, e.g. ``{META: 40%, AAPL: 60%}``.

    Rules:
    - at least one symbol, no duplicates;
    - percentages must sum to 100 within ``SUM_TOLERANCE`` (0.0001 points);
    - a 0% entry is valid and means "hold nothing of this symbol".

    A sum inside the tolerance but not exactly 100 (e.g. three times 33.3333 =
    99.9999) is accepted and normalized proportionally in
    :meth:`normalized_targets`, so targets always add up to the full base.
    """

    targets: Mapping[Symbol, Percentage]

    def __init__(self, targets: Mapping[Symbol, Percentage]) -> None:
        if not targets:
            raise InvalidAllocationError("Allocation must contain at least one symbol")
        total = sum((pct.value for pct in targets.values()), ZERO)
        if abs(total - HUNDRED) > SUM_TOLERANCE:
            raise InvalidAllocationError(f"Allocation percentages must sum to 100, got {total}")
        object.__setattr__(self, "targets", MappingProxyType(dict(targets)))

    def __deepcopy__(self, memo: dict[int, object]) -> Allocation:
        return self

    @classmethod
    def from_pairs(
        cls, pairs: Iterable[tuple[Symbol | str, Percentage | DecimalInput]]
    ) -> Allocation:
        targets: dict[Symbol, Percentage] = {}
        for raw_symbol, raw_pct in pairs:
            symbol = raw_symbol if isinstance(raw_symbol, Symbol) else Symbol(raw_symbol)
            if symbol in targets:
                raise InvalidAllocationError(f"Duplicated symbol in allocation: {symbol}")
            targets[symbol] = raw_pct if isinstance(raw_pct, Percentage) else Percentage(raw_pct)
        return cls(targets)

    @property
    def symbols(self) -> frozenset[Symbol]:
        return frozenset(self.targets)

    @property
    def positive_symbols(self) -> frozenset[Symbol]:
        return frozenset(s for s, pct in self.targets.items() if not pct.is_zero)

    def normalized_targets(self) -> dict[Symbol, Decimal]:
        """Percentage points per symbol, rescaled so they add up to exactly 100."""
        total = sum((pct.value for pct in self.targets.values()), ZERO)
        if total == HUNDRED:
            return {s: pct.value for s, pct in self.targets.items()}
        return {s: pct.value * HUNDRED / total for s, pct in self.targets.items()}
