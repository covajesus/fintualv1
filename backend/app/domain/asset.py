from typing import Protocol

from app.domain.symbol import Symbol


class Asset(Protocol):
    """Minimal contract the portfolio needs from anything it can hold.

    ``Portfolio.rebalance()`` only relies on these attributes plus a
    ``PriceSnapshot``; adding a Bond or Fund means a new class and a price
    adapter, without touching the rebalancing algorithm.
    """

    @property
    def symbol(self) -> Symbol: ...

    @property
    def currency(self) -> str: ...

    @property
    def asset_class(self) -> str: ...
