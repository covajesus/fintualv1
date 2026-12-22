"""Minimal real-market adapter, kept behind the same ``PriceProvider`` port.

Expected upstream contract (one batch request per calculation)::

    GET {base_url}/quotes?symbols=AAPL,META
    -> {"quotes": [{"symbol": "AAPL", "price": "200.10", "currency": "USD",
                    "observed_at": "2026-12-21T15:00:00Z"}]}

It adds a request timeout, a small retry on transport errors and a short
in-process cache. It is not wired by default: the demo uses
``InMemoryPriceProvider`` so nothing depends on external APIs. Market hours are
the provider's concern; the domain only checks freshness against ``now``.
"""

import json
import logging
import time
from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.application.ports.clock import Clock
from app.domain.asset import Asset
from app.domain.price_snapshot import PriceSnapshot
from app.domain.symbol import Symbol

logger = logging.getLogger(__name__)

Fetch = Callable[[str, dict[str, str], float], dict[str, Any]]


def _http_get_json(url: str, headers: dict[str, str], timeout: float) -> dict[str, Any]:
    with urlopen(Request(url, headers=headers), timeout=timeout) as response:
        payload: dict[str, Any] = json.load(response)
        return payload


class MarketDataPriceProvider:
    def __init__(
        self,
        base_url: str,
        clock: Clock,
        *,
        api_key: str = "",
        timeout_seconds: float = 3.0,
        retries: int = 2,
        cache_ttl: timedelta = timedelta(seconds=30),
        fetch: Fetch = _http_get_json,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._clock = clock
        self._api_key = api_key
        self._timeout = timeout_seconds
        self._retries = retries
        self._cache_ttl = cache_ttl
        self._fetch = fetch
        self._cache: dict[tuple[Symbol, str], tuple[datetime, PriceSnapshot]] = {}

    def get_snapshots(self, assets: Sequence[Asset]) -> dict[Symbol, PriceSnapshot]:
        now = self._clock.now()
        result: dict[Symbol, PriceSnapshot] = {}
        missing: list[Asset] = []
        for asset in assets:
            cached = self._cache.get((asset.symbol, asset.currency))
            if cached and now - cached[0] <= self._cache_ttl:
                result[asset.symbol] = cached[1]
            else:
                missing.append(asset)
        if missing:
            for snapshot in self._fetch_quotes(missing):
                self._cache[(snapshot.symbol, snapshot.currency)] = (now, snapshot)
                result[snapshot.symbol] = snapshot
        return result

    def _fetch_quotes(self, assets: Sequence[Asset]) -> list[PriceSnapshot]:
        query = urlencode({"symbols": ",".join(str(a.symbol) for a in assets)})
        url = f"{self._base_url}/quotes?{query}"
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        payload = self._fetch_with_retry(url, headers)
        wanted = {a.symbol for a in assets}
        snapshots = []
        for quote in payload.get("quotes", []):
            snapshot = PriceSnapshot(
                Symbol(quote["symbol"]),
                Decimal(str(quote["price"])),
                quote["currency"],
                datetime.fromisoformat(quote["observed_at"].replace("Z", "+00:00")),
            )
            if snapshot.symbol in wanted:
                snapshots.append(snapshot)
        return snapshots

    def _fetch_with_retry(self, url: str, headers: dict[str, str]) -> dict[str, Any]:
        for attempt in range(self._retries + 1):
            try:
                return self._fetch(url, headers, self._timeout)
            except OSError:
                if attempt == self._retries:
                    raise
                logger.warning("Market data request failed (attempt %s), retrying", attempt + 1)
                time.sleep(0.2 * (attempt + 1))
        raise AssertionError("unreachable")
