from dataclasses import dataclass, field
from datetime import timedelta
from decimal import Decimal
from typing import ClassVar

from app.domain.decimals import ZERO
from app.domain.policies import ProportionalRedistributionPolicy, ZeroPricePolicy


@dataclass(frozen=True, slots=True)
class RebalanceConfig:
    """Tunable knobs of the rebalancing algorithm.

    - ``max_price_age``: snapshots older than this raise ``StalePriceError``. The
      domain knows nothing about market hours; it only compares ``observed_at``
      with the injected ``now``.
    - ``min_trade_amount``: diffs strictly below it are skipped (no dust orders).
    - ``drift_tolerance_pct``: percentage points of the target amount; a diff with
      ``abs(diff) <= target * pct / 100`` is considered "close enough".
    - ``zero_price_policy``: what to do with the weight of a zero-priced symbol.
    """

    max_price_age: timedelta = timedelta(minutes=15)
    min_trade_amount: Decimal = Decimal("1.00")
    drift_tolerance_pct: Decimal = ZERO
    zero_price_policy: ZeroPricePolicy = field(default_factory=ProportionalRedistributionPolicy)

    DEFAULT: ClassVar["RebalanceConfig"]

    def __post_init__(self) -> None:
        if self.max_price_age <= timedelta(0):
            raise ValueError("max_price_age must be positive")
        if self.min_trade_amount < ZERO or self.drift_tolerance_pct < ZERO:
            raise ValueError("Thresholds cannot be negative")


RebalanceConfig.DEFAULT = RebalanceConfig()
