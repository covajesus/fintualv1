"""New client journey: no allocation -> no funds -> first deposit -> later deposits."""

from decimal import Decimal

import pytest

from app.domain.exceptions import (
    AllocationNotDefinedError,
    InvalidAmountError,
    MixedCurrencyError,
)
from app.domain.money import Money
from app.domain.rebalance_plan import OrderReason, OrderSide, RebalanceMode, WarningCode
from tests.unit.domain.builders import (
    NOW,
    assert_cash_invariant,
    orders_by_symbol,
    portfolio,
    snapshots,
    usd,
)

BUY, SELL = OrderSide.BUY, OrderSide.SELL
ALLOCATION = {"META": 40, "AAPL": 60}
PRICES = snapshots({"META": 100, "AAPL": 200})
FIRST_PURCHASE = {
    "META": (BUY, Decimal("4"), Decimal("400.00")),
    "AAPL": (BUY, Decimal("3"), Decimal("600.00")),
}


def test_without_allocation_the_client_must_define_a_profile_first() -> None:
    with pytest.raises(AllocationNotDefinedError, match="allocation"):
        portfolio(cash=1000).rebalance(PRICES, now=NOW)


def test_with_allocation_but_no_money_returns_an_empty_plan() -> None:
    plan = portfolio(allocation=ALLOCATION).rebalance(PRICES, now=NOW)
    assert plan.orders == []
    assert [w.code for w in plan.warnings] == [WarningCode.NO_FUNDS]
    assert plan.unallocated_cash == usd(0)


def test_first_investment_via_cash_to_invest() -> None:
    plan = portfolio(allocation=ALLOCATION).rebalance(PRICES, now=NOW, cash_to_invest=usd(1000))
    assert orders_by_symbol(plan) == FIRST_PURCHASE
    assert {o.reason for o in plan.orders} == {OrderReason.NEW_POSITION}
    assert plan.unallocated_cash == usd(0)
    assert_cash_invariant(plan)


def test_first_investment_via_deposit() -> None:
    p = portfolio(allocation=ALLOCATION)
    p.deposit(usd(1000))
    plan = p.rebalance(PRICES, now=NOW)
    assert orders_by_symbol(plan) == FIRST_PURCHASE
    assert_cash_invariant(plan)


def test_later_deposit_in_full_mode_corrects_imbalance_without_selling() -> None:
    """META overweight ($600 vs $400 target before the deposit). With $500 new money
    the base is $1,500: targets $600 / $900, so the money alone fixes it."""
    p = portfolio(holdings={"META": 6, "AAPL": 2}, allocation=ALLOCATION)
    plan = p.rebalance(PRICES, now=NOW, cash_to_invest=usd(500))
    assert orders_by_symbol(plan) == {"AAPL": (BUY, Decimal("2.5"), Decimal("500.00"))}
    assert_cash_invariant(plan)


def test_later_deposit_in_invest_only_mode_only_buys() -> None:
    p = portfolio(holdings={"META": 6, "AAPL": 2}, allocation=ALLOCATION)
    plan = p.rebalance(PRICES, now=NOW, mode=RebalanceMode.INVEST_ONLY, cash_to_invest=usd(100))
    assert orders_by_symbol(plan) == {"AAPL": (BUY, Decimal("0.5"), Decimal("100.00"))}
    assert plan.unallocated_cash == usd(0)
    assert_cash_invariant(plan)


@pytest.mark.parametrize("amount", [usd("-0.01"), usd(-100)])
def test_negative_cash_to_invest_is_rejected(amount: Money) -> None:
    with pytest.raises(InvalidAmountError):
        portfolio(allocation=ALLOCATION).rebalance(PRICES, now=NOW, cash_to_invest=amount)


def test_zero_cash_to_invest_is_allowed() -> None:
    plan = portfolio(cash=1000, allocation=ALLOCATION).rebalance(
        PRICES, now=NOW, cash_to_invest=usd(0)
    )
    assert orders_by_symbol(plan) == FIRST_PURCHASE


def test_cash_to_invest_in_another_currency_is_rejected() -> None:
    with pytest.raises(MixedCurrencyError):
        portfolio(allocation=ALLOCATION).rebalance(
            PRICES, now=NOW, cash_to_invest=Money("10", "EUR")
        )


def test_cash_to_invest_is_validated_before_the_allocation() -> None:
    with pytest.raises(InvalidAmountError):
        portfolio().rebalance(PRICES, now=NOW, cash_to_invest=usd(-1))
