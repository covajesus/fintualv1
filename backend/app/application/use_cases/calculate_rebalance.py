import logging
from dataclasses import dataclass
from decimal import Decimal

from app.application.ports.clock import Clock
from app.application.ports.price_provider import PriceProvider
from app.application.ports.unit_of_work import UnitOfWork
from app.application.use_cases._loading import load_portfolio
from app.domain.decimals import HUNDRED, ZERO, quantize_cents, quantize_percent
from app.domain.exceptions import InvalidPriceError, InvalidPriceSnapshotError
from app.domain.money import Money
from app.domain.portfolio import Portfolio
from app.domain.price_snapshot import PriceSnapshot
from app.domain.rebalance_config import RebalanceConfig
from app.domain.rebalance_plan import RebalanceMode, RebalancePlan
from app.domain.symbol import Symbol

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class CalculateRebalanceCommand:
    portfolio_id: str
    mode: RebalanceMode = RebalanceMode.FULL
    cash_to_invest: Decimal | None = None


@dataclass(frozen=True, slots=True)
class PositionValuation:
    symbol: Symbol
    quantity: Decimal
    price: Decimal
    value: Money
    current_weight_pct: Decimal
    target_weight_pct: Decimal


@dataclass(frozen=True, slots=True)
class RebalanceResult:
    plan: RebalancePlan
    total_value: Money
    positions: list[PositionValuation]


class CalculateRebalance:
    """Load the portfolio, fetch all prices in one batch, and ask the domain for a plan.

    Read-only: nothing is committed, and the plan itself is not persisted in v1.
    """

    def __init__(
        self,
        uow: UnitOfWork,
        price_provider: PriceProvider,
        clock: Clock,
        config: RebalanceConfig = RebalanceConfig.DEFAULT,
    ) -> None:
        self._uow = uow
        self._price_provider = price_provider
        self._clock = clock
        self._config = config

    def execute(self, command: CalculateRebalanceCommand) -> RebalanceResult:
        with self._uow as uow:
            portfolio = load_portfolio(uow, command.portfolio_id)
        cash_to_invest = (
            None
            if command.cash_to_invest is None
            else Money(command.cash_to_invest, portfolio.currency)
        )
        try:
            snapshots = self._price_provider.get_snapshots(portfolio.assets_to_price())
            plan = portfolio.rebalance(
                snapshots,
                now=self._clock.now(),
                mode=command.mode,
                cash_to_invest=cash_to_invest,
                config=self._config,
            )
        except (InvalidPriceError, InvalidPriceSnapshotError):
            logger.error(
                "Corrupt market data while rebalancing portfolio %s",
                portfolio.id,
                exc_info=True,
            )
            raise
        return RebalanceResult(
            plan=plan,
            total_value=portfolio.total_value(snapshots),
            positions=_valuate(portfolio, snapshots),
        )


def _valuate(
    portfolio: Portfolio, snapshots: dict[Symbol, PriceSnapshot]
) -> list[PositionValuation]:
    """Current vs target weights per symbol for display; uses the same snapshots."""
    total = portfolio.total_value(snapshots).amount
    targets = portfolio.allocation.normalized_targets() if portfolio.allocation else {}
    positions = []
    for asset in portfolio.assets_to_price():
        quantity = portfolio.quantity_of(asset.symbol)
        price = snapshots[asset.symbol].price
        value = quantize_cents(quantity * price)
        positions.append(
            PositionValuation(
                symbol=asset.symbol,
                quantity=quantity,
                price=price,
                value=Money(value, portfolio.currency),
                current_weight_pct=quantize_percent(value * HUNDRED / total)
                if total > ZERO
                else ZERO,
                target_weight_pct=quantize_percent(targets.get(asset.symbol, ZERO)),
            )
        )
    return positions
