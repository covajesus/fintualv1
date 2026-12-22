"""Portfolio aggregate and its rebalancing algorithm.

Reading guide
-------------
A portfolio owns cash, a set of holdings (at most one per symbol) and an optional
target ``Allocation`` (e.g. META 40% / AAPL 60%). ``rebalance()`` answers the
challenge question: *which stocks should be sold and which bought to match the
allocation?* It is a pure calculation: it never mutates the portfolio, executes
trades or persists anything. It returns a ``RebalancePlan``.

The algorithm, in order (each step maps to a block in ``rebalance()``):

1. Validate ``cash_to_invest`` (None = 0, never negative, same currency).
2. Require an allocation (absent -> ``AllocationNotDefinedError``: onboarding).
3. Collect the symbols involved: held symbols + positively allocated symbols.
4. Validate one snapshot per symbol: missing, stale, future, inconsistent or
   negative prices abort the whole calculation. We never return a partial plan
   built on corrupt data. A price of 0 is valid but makes the symbol untradeable.
5. ``base = cash + value of tradeable holdings + cash_to_invest``. If the base is
   0 there is nothing to do: empty plan + ``NO_FUNDS``.
6. Effective targets: the ``ZeroPricePolicy`` decides what happens with the weight
   of zero-priced symbols. Then, per tradeable symbol (shared by both share modes):
   ``target = base * pct``, ``current = qty * price``, ``diff = target - current``,
   all quantized to cents.
7. Thresholds: skip diffs below ``min_trade_amount`` or within the drift
   tolerance, except exits (target 0), which always sell the full position so no
   dust remains.
8. Sizing: the ``SizingStrategy`` converts money into shares
   (FRACTIONAL: amount rules; WHOLE: floor of target shares rules).
9. Mode: INVEST_ONLY drops every sell. In both modes buys are funded only by
   ``cash + cash_to_invest + sells``; if that is not enough, buys are scaled.
10. Cent residual (FRACTIONAL): quantizing each target to cents may leave a few
    cents unexplained; they are absorbed by the largest order.
11. ``unallocated_cash = cash + cash_to_invest + sells - buys`` (always >= 0).

Complexity is O(n + m) over holdings and allocation thanks to dicts keyed by
``Symbol``; there is no nested search.

Convergence: because trades happen at snapshot prices the base does not change
when a plan is applied, so a second run with the same snapshots yields the same
targets and only sub-threshold diffs, i.e. zero orders.

Out of scope in v1 (documented in the README): fees, taxes, spread, broker
execution and corporate actions. Holdings and prices are assumed adjusted to the
same corporate state (splits are handled upstream). A future ``FeePolicy`` would
reduce the cash received from sells before it funds buys.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from types import MappingProxyType

from app.domain.allocation import Allocation
from app.domain.asset import Asset
from app.domain.decimals import (
    HUNDRED,
    ZERO,
    DecimalInput,
    quantize_cents,
    quantize_percent,
)
from app.domain.exceptions import (
    AllocationNotDefinedError,
    InvalidAmountError,
    InvalidPortfolioError,
    InvalidQuantityError,
    MixedCurrencyError,
    PriceUnavailableError,
)
from app.domain.holding import Holding, parse_quantity
from app.domain.money import Money, normalize_currency
from app.domain.policies import BuyRequest, SizingStrategy, sizing_for
from app.domain.price_snapshot import PriceSnapshot
from app.domain.rebalance_config import RebalanceConfig
from app.domain.rebalance_plan import (
    OrderReason,
    OrderSide,
    RebalanceMode,
    RebalanceOrder,
    RebalancePlan,
    RebalanceWarning,
    ShareMode,
    SkippedSymbol,
    SkipReason,
    WarningCode,
)
from app.domain.stock import Stock
from app.domain.symbol import Symbol

MAX_NAME_LENGTH = 100


class Portfolio:
    def __init__(
        self,
        *,
        id: str,
        name: str,
        currency: str,
        share_mode: ShareMode = ShareMode.FRACTIONAL,
        cash: Money | None = None,
        holdings: Iterable[Holding] = (),
        allocation: Allocation | None = None,
        allocation_version: int = 0,
    ) -> None:
        clean_name = name.strip() if isinstance(name, str) else ""
        if not clean_name or len(clean_name) > MAX_NAME_LENGTH:
            raise InvalidPortfolioError(
                f"Portfolio name must have between 1 and {MAX_NAME_LENGTH} characters"
            )
        if allocation_version < 0:
            raise InvalidPortfolioError("allocation_version cannot be negative")
        self.id = id
        self.name = clean_name
        self.currency = normalize_currency(currency)
        self.share_mode = ShareMode(share_mode)
        self._cash = Money.zero(self.currency)
        if cash is not None:
            self._check_currency(cash.currency)
            if cash.is_negative:
                raise InvalidAmountError("Cash cannot be negative")
            self._cash = cash
        self._holdings: dict[Symbol, Holding] = {}
        for holding in holdings:
            existing = self._holdings.get(holding.asset.symbol)
            extra = existing.quantity if existing else ZERO
            self._set_holding(holding.asset, holding.quantity + extra)
        self._allocation = allocation
        self._allocation_version = allocation_version

    # ------------------------------------------------------------------ state

    @property
    def cash(self) -> Money:
        return self._cash

    @property
    def holdings(self) -> Mapping[Symbol, Holding]:
        return MappingProxyType(self._holdings)

    @property
    def allocation(self) -> Allocation | None:
        return self._allocation

    @property
    def allocation_version(self) -> int:
        return self._allocation_version

    def quantity_of(self, symbol: Symbol) -> Decimal:
        holding = self._holdings.get(symbol)
        return holding.quantity if holding else ZERO

    # -------------------------------------------------------------- commands

    def set_allocation(self, allocation: Allocation) -> None:
        """Replace the whole allocation atomically.

        ``Allocation`` validates itself on construction, so by the time we get
        here it is complete and valid; the version only moves forward on success.
        """
        if not isinstance(allocation, Allocation):
            raise AllocationNotDefinedError("A valid allocation is required")
        self._allocation = allocation
        self._allocation_version += 1

    def deposit(self, amount: Money) -> None:
        if amount.currency != self.currency or not amount.is_positive:
            raise InvalidAmountError(
                f"Deposit must be a positive amount in {self.currency}, got {amount}"
            )
        self._cash = self._cash + amount

    def upsert_holding(self, asset: Asset, quantity: DecimalInput) -> None:
        """Set the absolute quantity held of ``asset`` (replace, not add).

        Zero removes the position. Duplicated holdings passed to the constructor
        are instead summed, because they represent separate lots of one position.
        """
        self._set_holding(asset, parse_quantity(quantity))

    def _set_holding(self, asset: Asset, quantity: Decimal) -> None:
        self._check_currency(asset.currency)
        if self.share_mode is ShareMode.WHOLE and quantity != quantity.to_integral_value():
            raise InvalidQuantityError(
                f"Portfolio uses whole shares; {quantity} {asset.symbol} is fractional"
            )
        if quantity == ZERO:
            self._holdings.pop(asset.symbol, None)
        else:
            self._holdings[asset.symbol] = Holding(asset, quantity)

    def _check_currency(self, currency: str) -> None:
        if currency != self.currency:
            raise MixedCurrencyError(
                f"Portfolio is in {self.currency}; got an amount/asset in {currency}"
            )

    # --------------------------------------------------------------- queries

    def total_value(self, snapshots: Mapping[Symbol, PriceSnapshot]) -> Money:
        """``cash + sum(quantity * current_price)``. Never a silent partial sum."""
        total = self._cash
        for symbol, holding in self._holdings.items():
            snapshot = snapshots.get(symbol)
            if snapshot is None:
                raise PriceUnavailableError(f"No price available for {symbol}")
            total = total + Money(
                holding.quantity * snapshot.price_for(symbol, holding.asset.currency),
                self.currency,
            )
        return total

    def assets_to_price(self) -> list[Asset]:
        """Assets whose price ``rebalance()`` needs, so callers can fetch them in batch."""
        allocated = self._allocation.positive_symbols if self._allocation else frozenset()
        assets: dict[Symbol, Asset] = {s: Stock(s, self.currency) for s in allocated}
        assets.update({s: h.asset for s, h in self._holdings.items()})
        return [assets[s] for s in sorted(assets)]

    # ------------------------------------------------------------- rebalance

    def rebalance(
        self,
        snapshots: Mapping[Symbol, PriceSnapshot],
        *,
        now: datetime,
        mode: RebalanceMode = RebalanceMode.FULL,
        cash_to_invest: Money | None = None,
        config: RebalanceConfig = RebalanceConfig.DEFAULT,
    ) -> RebalancePlan:
        if now.tzinfo is None:
            raise ValueError("now must be timezone-aware")

        # 1-2. Inputs that make the request itself invalid.
        investment = self._validated_investment(cash_to_invest)
        if self._allocation is None:
            raise AllocationNotDefinedError(
                "Define the portfolio allocation (investor profile) before rebalancing"
            )

        # 3-4. All-or-nothing price validation.
        prices = self._validated_prices(snapshots, now, config)

        calc = _Calculation(self, investment, now, mode, config)
        tradeable: dict[Symbol, Decimal] = {}
        for symbol, price in prices.items():
            if price == ZERO:
                calc.warn(
                    WarningCode.ZERO_PRICE,
                    symbol,
                    f"{symbol} is priced at 0: it is not traded in this plan",
                )
            else:
                tradeable[symbol] = price

        # 5. Base.
        holdings_value = sum(
            (quantize_cents(self.quantity_of(s) * p) for s, p in tradeable.items()), ZERO
        )
        base = self._cash.amount + investment.amount + holdings_value
        if base == ZERO:
            calc.warn(WarningCode.NO_FUNDS, None, "There is no cash or invested value yet")
            return calc.build()

        # 6. Effective targets and the shared target/current/diff calculation.
        targets = config.zero_price_policy.effective_targets(
            self._allocation.normalized_targets(), tradeable.keys()
        )
        if not targets:
            calc.warn(
                WarningCode.NO_TRADEABLE_STOCKS,
                None,
                "No allocated stock can be traded; available cash stays unallocated",
            )
        lines = [
            _Line.build(symbol, price, self.quantity_of(symbol), targets.get(symbol, ZERO), base)
            for symbol, price in sorted(tradeable.items())
        ]

        # 7-8. Thresholds and sizing per symbol.
        for line in lines:
            calc.consider(line)

        # 9. Buys can only spend what the plan has.
        scaled = calc.fund_buys()

        # 10. Cents lost when quantizing each target go to the largest order.
        if self.share_mode is ShareMode.FRACTIONAL and not scaled:
            exact_invested = quantize_cents(base * sum(targets.values(), ZERO) / HUNDRED)
            calc.absorb_residual(sum((ln.target for ln in lines), ZERO) - exact_invested)

        # 11. Plan with exact cash accounting.
        return calc.build()

    def _validated_investment(self, cash_to_invest: Money | None) -> Money:
        if cash_to_invest is None:
            return Money.zero(self.currency)
        if cash_to_invest.currency != self.currency:
            raise MixedCurrencyError(
                f"cash_to_invest is in {cash_to_invest.currency}, portfolio is in {self.currency}"
            )
        if cash_to_invest.is_negative:
            raise InvalidAmountError("cash_to_invest cannot be negative")
        return cash_to_invest

    def _validated_prices(
        self,
        snapshots: Mapping[Symbol, PriceSnapshot],
        now: datetime,
        config: RebalanceConfig,
    ) -> dict[Symbol, Decimal]:
        prices: dict[Symbol, Decimal] = {}
        for asset in self.assets_to_price():
            snapshot = snapshots.get(asset.symbol)
            if snapshot is None:
                raise PriceUnavailableError(f"No price available for {asset.symbol}")
            price = snapshot.price_for(asset.symbol, asset.currency)
            snapshot.ensure_fresh(now, config.max_price_age)
            prices[asset.symbol] = price
        return prices


@dataclass(frozen=True, slots=True)
class _Line:
    """The shared money calculation for one tradeable symbol (both share modes)."""

    symbol: Symbol
    price: Decimal
    quantity: Decimal
    target_pct: Decimal
    current: Decimal
    target: Decimal
    diff: Decimal
    current_weight_pct: Decimal

    @classmethod
    def build(
        cls, symbol: Symbol, price: Decimal, quantity: Decimal, target_pct: Decimal, base: Decimal
    ) -> _Line:
        current = quantize_cents(quantity * price)
        target = quantize_cents(base * target_pct / HUNDRED)
        return cls(
            symbol=symbol,
            price=price,
            quantity=quantity,
            target_pct=target_pct,
            current=current,
            target=target,
            diff=target - current,
            current_weight_pct=quantize_percent(current * HUNDRED / base),
        )

    @property
    def is_exit(self) -> bool:
        return self.target_pct == ZERO and self.quantity > ZERO


@dataclass(slots=True)
class _Draft:
    line: _Line
    side: OrderSide
    quantity: Decimal
    amount: Decimal

    @property
    def reason(self) -> OrderReason:
        if self.side is OrderSide.BUY:
            if self.line.quantity == ZERO:
                return OrderReason.NEW_POSITION
            return OrderReason.UNDERWEIGHT
        return OrderReason.EXIT_POSITION if self.line.is_exit else OrderReason.OVERWEIGHT


class _Calculation:
    """Mutable scratchpad for one ``rebalance()`` call; the portfolio is untouched."""

    def __init__(
        self,
        portfolio: Portfolio,
        investment: Money,
        now: datetime,
        mode: RebalanceMode,
        config: RebalanceConfig,
    ) -> None:
        self.portfolio = portfolio
        self.investment = investment
        self.now = now
        self.mode = mode
        self.config = config
        self.sizing: SizingStrategy = sizing_for(portfolio.share_mode)
        self.sells: list[_Draft] = []
        self.buys: list[_Draft] = []
        self.warnings: list[RebalanceWarning] = []
        self.skipped: list[SkippedSymbol] = []

    def warn(self, code: WarningCode, symbol: Symbol | None, message: str) -> None:
        self.warnings.append(RebalanceWarning(code, symbol, message))

    def skip(self, line: _Line, reason: SkipReason, diff: Decimal | None = None) -> None:
        amount = line.diff if diff is None else diff
        self.skipped.append(
            SkippedSymbol(line.symbol, reason, Money(amount, self.portfolio.currency))
        )

    def _money(self, amount: Decimal) -> Money:
        return Money(amount, self.portfolio.currency)

    # 7-8 -------------------------------------------------------------------

    def consider(self, line: _Line) -> None:
        if line.diff == ZERO:
            return
        if line.diff < ZERO and self.mode is RebalanceMode.INVEST_ONLY:
            return
        if line.is_exit:
            self.sells.append(_Draft(line, OrderSide.SELL, line.quantity, line.current))
            return
        reason = self._threshold_skip(line)
        if reason is not None:
            self.skip(line, reason)
            return

        if self.portfolio.share_mode is ShareMode.WHOLE and ZERO < line.target < line.price:
            self.warn(
                WarningCode.BELOW_ONE_SHARE,
                line.symbol,
                f"Target {line.target} for {line.symbol} is below one share ({line.price})",
            )
        delta, amount = self.sizing.size(
            target_amount=line.target,
            current_quantity=line.quantity,
            diff=line.diff,
            price=line.price,
        )
        if delta == ZERO or amount == ZERO:
            self.skip(line, SkipReason.BELOW_ONE_SHARE)
        elif delta > ZERO:
            self.buys.append(_Draft(line, OrderSide.BUY, delta, amount))
        elif self.mode is RebalanceMode.FULL:
            self.sells.append(_Draft(line, OrderSide.SELL, -delta, amount))

    def _threshold_skip(self, line: _Line) -> SkipReason | None:
        magnitude = abs(line.diff)
        if magnitude < self.config.min_trade_amount:
            return SkipReason.BELOW_MIN_TRADE
        tolerance = line.target * self.config.drift_tolerance_pct / HUNDRED
        if line.target > ZERO and magnitude <= tolerance:
            return SkipReason.BELOW_DRIFT_TOLERANCE
        return None

    # 9 ---------------------------------------------------------------------

    def _total(self, drafts: list[_Draft]) -> Decimal:
        return sum((d.amount for d in drafts), ZERO)

    def unallocated(self) -> Decimal:
        return (
            self.portfolio.cash.amount
            + self.investment.amount
            + self._total(self.sells)
            - self._total(self.buys)
        )

    def fund_buys(self) -> bool:
        """Make sure buys never spend more than cash + new money + sells.

        Returns True when buys had to be scaled down.
        """
        if not self.buys:
            return False
        budget = self.portfolio.cash.amount + self.investment.amount + self._total(self.sells)
        if self._total(self.buys) <= budget:
            return False
        if budget <= ZERO:
            self.buys = []
            self.warn(WarningCode.NO_FUNDS, None, "There is no cash available to buy")
            return True

        requests = [BuyRequest(d.line.price, d.quantity, d.amount) for d in self.buys]
        funded: list[_Draft] = []
        for draft, (quantity, amount) in zip(
            self.buys, self.sizing.scale_buys(requests, budget), strict=True
        ):
            if quantity == ZERO or amount < self.config.min_trade_amount:
                self.skip(draft.line, SkipReason.BELOW_MIN_TRADE, amount)
            else:
                funded.append(_Draft(draft.line, OrderSide.BUY, quantity, amount))
        self.buys = funded
        return True

    # 10 --------------------------------------------------------------------

    def absorb_residual(self, residual: Decimal) -> None:
        """Move ``residual`` cents of spending onto the largest order.

        ``residual > 0`` means targets added up to more than the exact base, so we
        spend that much less; ``< 0`` means we can spend a bit more (never more
        than the cash left). Orders never become zero/negative, sells never exceed
        the position, and exits keep selling the full position.
        """
        if residual < ZERO:
            residual = -min(-residual, self.unallocated())
        if residual == ZERO:
            return
        candidates = sorted(
            (d for d in self.sells + self.buys if not d.line.is_exit),
            key=lambda d: (-d.amount, d.line.symbol),
        )
        for draft in candidates:
            change = -residual if draft.side is OrderSide.BUY else residual
            amount = draft.amount + change
            if amount <= ZERO:
                continue
            quantity = self.sizing.quantity_for(amount, draft.line.price)
            if quantity <= ZERO or (
                draft.side is OrderSide.SELL and quantity > draft.line.quantity
            ):
                continue
            draft.amount, draft.quantity = amount, quantity
            return

    # 11 --------------------------------------------------------------------

    def build(self) -> RebalancePlan:
        unallocated = self.unallocated()
        if unallocated < ZERO:
            raise ArithmeticError(f"Cash invariant violated: unallocated {unallocated} < 0")
        drafts = sorted(self.sells, key=lambda d: d.line.symbol) + sorted(
            self.buys, key=lambda d: d.line.symbol
        )
        orders = [
            RebalanceOrder(
                symbol=d.line.symbol,
                side=d.side,
                quantity=d.quantity,
                amount=self._money(d.amount),
                price=d.line.price,
                current_weight_pct=d.line.current_weight_pct,
                target_weight_pct=quantize_percent(d.line.target_pct),
                reason=d.reason,
            )
            for d in drafts
        ]
        return RebalancePlan(
            orders=orders,
            warnings=sorted(self.warnings, key=lambda w: (w.code, str(w.symbol or ""))),
            skipped=sorted(self.skipped, key=lambda s: s.symbol),
            mode=self.mode,
            share_mode=self.portfolio.share_mode,
            currency=self.portfolio.currency,
            cash_before=self.portfolio.cash,
            cash_to_invest=self.investment,
            unallocated_cash=self._money(unallocated),
            calculated_at=self.now,
            expires_at=self.now + self.config.max_price_age,
        )
