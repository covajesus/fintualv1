from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest

from app.domain.exceptions import InvalidPriceError
from app.domain.stock import Stock
from app.domain.symbol import Symbol
from app.infrastructure.clock import SystemClock
from app.infrastructure.pricing.in_memory_price_provider import InMemoryPriceProvider
from app.infrastructure.pricing.market_data_price_provider import MarketDataPriceProvider
from tests.fakes import FIXED_NOW, FixedClock

AAPL, META, ZZZZ = (
    Stock(Symbol("AAPL"), "USD"),
    Stock(Symbol("META"), "USD"),
    Stock(Symbol("ZZZZ"), "USD"),
)


def test_system_clock_is_utc_aware() -> None:
    assert SystemClock().now().tzinfo is not None


class TestInMemoryPriceProvider:
    def test_stamps_demo_prices_with_clock_now(self) -> None:
        snaps = InMemoryPriceProvider(FixedClock()).get_snapshots([AAPL, META, ZZZZ])
        assert set(snaps) == {Symbol("AAPL"), Symbol("META")}
        assert snaps[Symbol("META")].price == Decimal("350")
        assert snaps[Symbol("META")].observed_at == FIXED_NOW

    def test_quotes_in_the_asset_currency(self) -> None:
        snaps = InMemoryPriceProvider(FixedClock()).get_snapshots([Stock(Symbol("AAPL"), "EUR")])
        assert snaps[Symbol("AAPL")].currency == "EUR"

    def test_negative_custom_price_is_rejected(self) -> None:
        provider = InMemoryPriceProvider(FixedClock(), {"AAPL": Decimal("-1")})
        with pytest.raises(InvalidPriceError):
            provider.get_snapshots([AAPL])


class TestMarketDataPriceProvider:
    def make(self, responses: list[Any]) -> tuple[MarketDataPriceProvider, list[str]]:
        urls: list[str] = []

        def fetch(url: str, headers: dict[str, str], timeout: float) -> dict[str, Any]:
            urls.append(url)
            response = responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return response  # type: ignore[no-any-return]

        provider = MarketDataPriceProvider(
            "https://quotes.example/", FixedClock(), api_key="k", fetch=fetch
        )
        return provider, urls

    def quote(self, symbol: str, price: str) -> dict[str, str]:
        return {
            "symbol": symbol,
            "price": price,
            "currency": "USD",
            "observed_at": (FIXED_NOW - timedelta(seconds=5)).isoformat().replace("+00:00", "Z"),
        }

    def test_one_batch_request_and_cache(self) -> None:
        provider, urls = self.make(
            [
                {
                    "quotes": [
                        self.quote("AAPL", "200.5"),
                        self.quote("META", "350"),
                        self.quote("X", "1"),
                    ]
                }
            ]
        )
        first = provider.get_snapshots([AAPL, META])
        second = provider.get_snapshots([AAPL, META])
        assert urls == ["https://quotes.example/quotes?symbols=AAPL%2CMETA"]
        assert first == second
        assert first[Symbol("AAPL")].price == Decimal("200.5")

    def test_retries_transport_errors(self) -> None:
        provider, urls = self.make([OSError("boom"), {"quotes": [self.quote("AAPL", "1")]}])
        assert Symbol("AAPL") in provider.get_snapshots([AAPL])
        assert len(urls) == 2

    def test_gives_up_after_retries(self) -> None:
        provider, _ = self.make([OSError("1"), OSError("2"), OSError("3")])
        with pytest.raises(OSError, match="3"):
            provider.get_snapshots([AAPL])
