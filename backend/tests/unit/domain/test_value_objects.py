from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.domain.exceptions import (
    InvalidAllocationError,
    InvalidAmountError,
    InvalidPriceError,
    InvalidPriceSnapshotError,
    InvalidQuantityError,
    InvalidSymbolError,
    MixedCurrencyError,
    StalePriceError,
    UnsupportedCurrencyError,
)
from app.domain.holding import Holding
from app.domain.money import Money
from app.domain.percentage import Percentage
from app.domain.price_snapshot import PriceSnapshot
from app.domain.symbol import Symbol
from tests.unit.domain.builders import NOW, snapshot, stock, usd


class TestSymbol:
    @pytest.mark.parametrize(
        ("raw", "expected"), [("aapl", "AAPL"), ("  meta ", "META"), ("brk.b", "BRK.B")]
    )
    def test_normalizes_to_trimmed_uppercase(self, raw: str, expected: str) -> None:
        assert Symbol(raw).value == expected
        assert str(Symbol(raw)) == expected

    @pytest.mark.parametrize("raw", ["", "   ", "AAPL$", "TOOLONGSYMBOL1", "ME TA"])
    def test_rejects_invalid_symbols(self, raw: str) -> None:
        with pytest.raises(InvalidSymbolError):
            Symbol(raw)

    def test_rejects_non_strings(self) -> None:
        with pytest.raises(InvalidSymbolError):
            Symbol(123)  # type: ignore[arg-type]

    def test_equal_after_normalization(self) -> None:
        assert Symbol("aapl") == Symbol("AAPL")
        assert len({Symbol("aapl"), Symbol("AAPL")}) == 1


class TestMoney:
    def test_quantizes_to_cents_half_up(self) -> None:
        assert Money("10.005", "USD").amount == Decimal("10.01")
        assert Money("10.004", "usd").amount == Decimal("10.00")
        assert Money("10.004", "usd").currency == "USD"

    def test_rejects_float(self) -> None:
        with pytest.raises(InvalidAmountError):
            Money(0.1, "USD")  # type: ignore[arg-type]

    @pytest.mark.parametrize("raw", ["abc", "NaN", "Infinity"])
    def test_rejects_non_finite_or_garbage(self, raw: str) -> None:
        with pytest.raises(InvalidAmountError):
            Money(raw, "USD")

    def test_rejects_unsupported_currency(self) -> None:
        with pytest.raises(UnsupportedCurrencyError):
            Money("1", "CLP")
        with pytest.raises(UnsupportedCurrencyError):
            Money("1", None)  # type: ignore[arg-type]

    def test_arithmetic_and_comparison(self) -> None:
        assert usd("1.10") + usd("2.20") == usd("3.30")
        assert usd("5") - usd("7") == usd("-2")
        assert usd("1") < usd("2") <= usd("2") < usd("3")
        assert usd("3") > usd("2") >= usd("2")
        assert usd("0").is_zero
        assert usd("-1").is_negative
        assert usd("1").is_positive
        assert str(usd("1.5")) == "1.50 USD"

    def test_mixed_currencies_are_rejected(self) -> None:
        eur = Money("1", "EUR")
        for operation in (
            lambda: usd(1) + eur,
            lambda: usd(1) - eur,
            lambda: usd(1) < eur,
            lambda: usd(1) <= eur,
            lambda: usd(1) > eur,
            lambda: usd(1) >= eur,
        ):
            with pytest.raises(MixedCurrencyError):
                operation()


class TestPercentage:
    def test_quantizes_to_four_decimals(self) -> None:
        assert Percentage("33.33335").value == Decimal("33.3334")
        assert str(Percentage("40")) == "40.0000%"

    @pytest.mark.parametrize("raw", ["-0.0001", "100.0001", "-40"])
    def test_rejects_out_of_range(self, raw: str) -> None:
        with pytest.raises(InvalidAllocationError):
            Percentage(raw)

    def test_zero_is_valid(self) -> None:
        assert Percentage("0").is_zero


class TestPriceSnapshot:
    def test_quantizes_price_to_eight_decimals_and_converts_to_utc(self) -> None:
        local = datetime(2026, 12, 21, 12, 0, tzinfo=timezone(timedelta(hours=-3)))
        snap = PriceSnapshot(Symbol("AAPL"), Decimal("1.123456789"), "usd", local)
        assert snap.price == Decimal("1.12345679")
        assert snap.observed_at == datetime(2026, 12, 21, 15, 0, tzinfo=UTC)
        assert snap.currency == "USD"

    def test_negative_price_is_corrupt_data(self) -> None:
        with pytest.raises(InvalidPriceError):
            snapshot("AAPL", "-0.01")

    def test_zero_price_is_a_valid_fact(self) -> None:
        assert snapshot("AAPL", "0").price == 0

    def test_naive_timestamp_is_rejected(self) -> None:
        with pytest.raises(InvalidPriceSnapshotError):
            PriceSnapshot(Symbol("AAPL"), Decimal("1"), "USD", datetime(2026, 1, 1))

    def test_freshness(self) -> None:
        max_age = timedelta(minutes=15)
        snapshot("AAPL", 1, age=timedelta(minutes=15)).ensure_fresh(NOW, max_age)
        with pytest.raises(StalePriceError):
            snapshot("AAPL", 1, age=timedelta(minutes=15, seconds=1)).ensure_fresh(NOW, max_age)
        with pytest.raises(InvalidPriceSnapshotError):
            snapshot("AAPL", 1, age=timedelta(seconds=-1)).ensure_fresh(NOW, max_age)


class TestStock:
    def test_current_price_reads_matching_snapshot(self) -> None:
        aapl = stock("AAPL")
        assert aapl.asset_class == "STOCK"
        assert aapl.current_price(snapshot("AAPL", "200")) == Decimal("200")

    def test_current_price_rejects_other_symbol_or_currency(self) -> None:
        with pytest.raises(InvalidPriceSnapshotError):
            stock("AAPL").current_price(snapshot("META", "200"))
        with pytest.raises(InvalidPriceSnapshotError):
            stock("AAPL").current_price(snapshot("AAPL", "200", currency="EUR"))

    def test_value(self) -> None:
        assert stock("META").value(Decimal("1.5"), snapshot("META", "100.005")) == usd("150.01")

    def test_rejects_unsupported_currency(self) -> None:
        with pytest.raises(UnsupportedCurrencyError):
            stock("AAPL", "JPY")


class TestHolding:
    def test_accepts_up_to_eight_decimals(self) -> None:
        assert Holding(stock("AAPL"), Decimal("0.12345678")).quantity == Decimal("0.12345678")

    @pytest.mark.parametrize("raw", [Decimal("-1"), Decimal("0.123456789"), "x"])
    def test_rejects_invalid_quantities(self, raw: Decimal | str) -> None:
        with pytest.raises(InvalidQuantityError):
            Holding(stock("AAPL"), raw)

    def test_zero_is_empty(self) -> None:
        assert Holding(stock("AAPL"), 0).is_empty
