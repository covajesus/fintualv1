"""Small interchangeable strategies used by ``Portfolio.rebalance()``.

- ``ZeroPricePolicy``: what to do with the target weight of a symbol priced at 0.
- ``SizingStrategy``: how a money difference becomes a share quantity
  (FRACTIONAL vs WHOLE). Both modes share the same target/diff calculation; only
  this conversion differs.

FULL vs INVEST_ONLY is a single "may we sell?" rule, so it stays an ``if`` in
the portfolio instead of another strategy class.
"""

from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from app.domain.decimals import (
    HUNDRED,
    ZERO,
    floor_to_integer,
    quantize_cents,
    quantize_cents_down,
    quantize_quantity,
)
from app.domain.rebalance_plan import ShareMode
from app.domain.symbol import Symbol


class ZeroPricePolicy(Protocol):
    def effective_targets(
        self, targets: Mapping[Symbol, Decimal], tradeable: Set[Symbol]
    ) -> dict[Symbol, Decimal]:
        """Return positive target points for tradeable symbols only."""
        ...


def _positive_tradeable(
    targets: Mapping[Symbol, Decimal], tradeable: Set[Symbol]
) -> dict[Symbol, Decimal]:
    return {s: pct for s, pct in targets.items() if s in tradeable and pct > ZERO}


@dataclass(frozen=True, slots=True)
class ProportionalRedistributionPolicy:
    """Default. The weight of a zero-priced symbol is spread proportionally over the
    remaining tradeable symbols: META 40% at $0, AAPL 30%, MSFT 30% -> 50% / 50%.

    Rationale: the client wants to be fully invested; leaving money idle because a
    company went bankrupt would silently change their risk profile.
    """

    def effective_targets(
        self, targets: Mapping[Symbol, Decimal], tradeable: Set[Symbol]
    ) -> dict[Symbol, Decimal]:
        kept = _positive_tradeable(targets, tradeable)
        total = sum(kept.values(), ZERO)
        if total in (ZERO, HUNDRED):
            return kept
        return {s: pct * HUNDRED / total for s, pct in kept.items()}


@dataclass(frozen=True, slots=True)
class KeepAsCashPolicy:
    """Alternative. The weight of a zero-priced symbol stays in cash
    (``unallocated_cash``) until a human decides what to do."""

    def effective_targets(
        self, targets: Mapping[Symbol, Decimal], tradeable: Set[Symbol]
    ) -> dict[Symbol, Decimal]:
        return _positive_tradeable(targets, tradeable)


@dataclass(frozen=True, slots=True)
class BuyRequest:
    price: Decimal
    quantity: Decimal
    amount: Decimal


class SizingStrategy(Protocol):
    def size(
        self, *, target_amount: Decimal, current_quantity: Decimal, diff: Decimal, price: Decimal
    ) -> tuple[Decimal, Decimal]:
        """Return ``(signed quantity delta, absolute amount)`` for a money diff."""
        ...

    def quantity_for(self, amount: Decimal, price: Decimal) -> Decimal: ...

    def scale_buys(
        self, requests: Sequence[BuyRequest], budget: Decimal
    ) -> list[tuple[Decimal, Decimal]]:
        """Shrink buys to fit ``budget``; return ``(quantity, amount)`` per request."""
        ...


def _scale_factor(requests: Sequence[BuyRequest], budget: Decimal) -> Decimal:
    desired = sum((r.amount for r in requests), ZERO)
    return budget / desired


@dataclass(frozen=True, slots=True)
class FractionalSizing:
    """The amount rules: quantity = diff / price, 8 decimals, ROUND_HALF_UP.

    This lets a $100 portfolio own a slice of a $600 stock and reach 40/60 exactly.
    """

    def size(
        self, *, target_amount: Decimal, current_quantity: Decimal, diff: Decimal, price: Decimal
    ) -> tuple[Decimal, Decimal]:
        quantity = quantize_quantity(diff / price)
        if -quantity > current_quantity:
            return -current_quantity, quantize_cents(current_quantity * price)
        return quantity, abs(diff)

    def quantity_for(self, amount: Decimal, price: Decimal) -> Decimal:
        return quantize_quantity(amount / price)

    def scale_buys(
        self, requests: Sequence[BuyRequest], budget: Decimal
    ) -> list[tuple[Decimal, Decimal]]:
        """Scale proportionally, rounding down, then give the leftover cents to the
        largest buy so the whole budget is spent exactly."""
        factor = _scale_factor(requests, budget)
        amounts = [quantize_cents_down(r.amount * factor) for r in requests]
        leftover = budget - sum(amounts, ZERO)
        if leftover > ZERO:
            largest = max(range(len(amounts)), key=lambda i: amounts[i])
            amounts[largest] += leftover
        return [
            (self.quantity_for(amount, r.price), amount)
            for r, amount in zip(requests, amounts, strict=True)
        ]


@dataclass(frozen=True, slots=True)
class WholeSharesSizing:
    """The quantity rules: target shares = floor(target_amount / price).

    A buy is never rounded up: exceeding the target only because a share does not
    fit is wrong. Consequences, by design: a residual cash below one share price
    may remain, and a sell can exceed the theoretical money diff because the
    integer target is floored.
    """

    def size(
        self, *, target_amount: Decimal, current_quantity: Decimal, diff: Decimal, price: Decimal
    ) -> tuple[Decimal, Decimal]:
        delta = floor_to_integer(target_amount / price) - current_quantity
        return delta, quantize_cents(abs(delta) * price)

    def quantity_for(self, amount: Decimal, price: Decimal) -> Decimal:
        return floor_to_integer(amount / price)

    def scale_buys(
        self, requests: Sequence[BuyRequest], budget: Decimal
    ) -> list[tuple[Decimal, Decimal]]:
        """Floor each proportionally scaled buy, then top up one share at a time
        while cash allows. The top-up guarantees that any remaining under-target
        symbol costs more than the leftover cash, which makes a second run converge.
        """
        factor = _scale_factor(requests, budget)
        quantities = [
            min(r.quantity, self.quantity_for(r.amount * factor, r.price)) for r in requests
        ]
        remaining = budget - sum(
            (quantize_cents(q * r.price) for q, r in zip(quantities, requests, strict=True)), ZERO
        )
        bought = True
        while bought:
            bought = False
            for i, request in enumerate(requests):
                if quantities[i] >= request.quantity:
                    continue
                step = quantize_cents((quantities[i] + 1) * request.price) - quantize_cents(
                    quantities[i] * request.price
                )
                if step <= remaining:
                    quantities[i] += 1
                    remaining -= step
                    bought = True
        return [(q, quantize_cents(q * r.price)) for q, r in zip(quantities, requests, strict=True)]


def sizing_for(share_mode: ShareMode) -> SizingStrategy:
    if share_mode is ShareMode.WHOLE:
        return WholeSharesSizing()
    return FractionalSizing()
