from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from app.domain.money import Money
from app.domain.symbol import Symbol


class ShareMode(StrEnum):
    """How quantities are sized.

    FRACTIONAL: the amount rules; quantity = amount / price (8 decimals).
    WHOLE: the quantity rules; only integer shares, amount derived from them.
    """

    FRACTIONAL = "FRACTIONAL"
    WHOLE = "WHOLE"


class RebalanceMode(StrEnum):
    """FULL buys and sells to reach the target; INVEST_ONLY never sells."""

    FULL = "FULL"
    INVEST_ONLY = "INVEST_ONLY"


class OrderSide(StrEnum):
    BUY = "BUY"
    SELL = "SELL"


class OrderReason(StrEnum):
    NEW_POSITION = "NEW_POSITION"
    UNDERWEIGHT = "UNDERWEIGHT"
    OVERWEIGHT = "OVERWEIGHT"
    EXIT_POSITION = "EXIT_POSITION"


class WarningCode(StrEnum):
    ZERO_PRICE = "ZERO_PRICE"
    NO_TRADEABLE_STOCKS = "NO_TRADEABLE_STOCKS"
    NO_FUNDS = "NO_FUNDS"
    BELOW_ONE_SHARE = "BELOW_ONE_SHARE"


class SkipReason(StrEnum):
    BELOW_MIN_TRADE = "BELOW_MIN_TRADE"
    BELOW_DRIFT_TOLERANCE = "BELOW_DRIFT_TOLERANCE"
    BELOW_ONE_SHARE = "BELOW_ONE_SHARE"


@dataclass(frozen=True, slots=True)
class RebalanceOrder:
    symbol: Symbol
    side: OrderSide
    quantity: Decimal
    amount: Money
    price: Decimal
    current_weight_pct: Decimal
    target_weight_pct: Decimal
    reason: OrderReason


@dataclass(frozen=True, slots=True)
class RebalanceWarning:
    code: WarningCode
    symbol: Symbol | None
    message: str


@dataclass(frozen=True, slots=True)
class SkippedSymbol:
    symbol: Symbol
    reason: SkipReason
    diff_amount: Money


@dataclass(frozen=True, slots=True)
class RebalancePlan:
    """A recommendation computed from specific price snapshots.

    It executes nothing. Prices move after ``calculated_at``; past ``expires_at``
    (or if execution prices slip materially) the plan must be recalculated.

    Cash invariant, exact to the cent::

        unallocated_cash = cash_before + cash_to_invest + sum(SELL) - sum(BUY)
    """

    orders: list[RebalanceOrder]
    warnings: list[RebalanceWarning]
    skipped: list[SkippedSymbol]
    mode: RebalanceMode
    share_mode: ShareMode
    currency: str
    cash_before: Money
    cash_to_invest: Money
    unallocated_cash: Money
    calculated_at: datetime
    expires_at: datetime

    def total(self, side: OrderSide) -> Money:
        total = Money.zero(self.currency)
        for order in self.orders:
            if order.side is side:
                total = total + order.amount
        return total
