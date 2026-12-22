"""Property-based checks of the invariants that must hold for any valid input."""

from dataclasses import dataclass
from decimal import Decimal

from hypothesis import given, settings
from hypothesis import strategies as st

from app.domain.allocation import Allocation
from app.domain.holding import Holding
from app.domain.portfolio import Portfolio
from app.domain.price_snapshot import PriceSnapshot
from app.domain.rebalance_plan import OrderSide, RebalanceMode, RebalancePlan, ShareMode
from app.domain.symbol import Symbol
from tests.unit.domain.builders import NOW, apply_plan, assert_cash_invariant, snapshot, stock, usd

POOL = ["AAPL", "META", "MSFT", "NVDA", "TSLA", "BRK.B"]


@dataclass(frozen=True)
class Scenario:
    portfolio: Portfolio
    prices: dict[Symbol, PriceSnapshot]
    mode: RebalanceMode
    cash_to_invest: Decimal

    def rebalance(self, target: Portfolio | None = None) -> RebalancePlan:
        return (target or self.portfolio).rebalance(
            self.prices, now=NOW, mode=self.mode, cash_to_invest=usd(self.cash_to_invest)
        )


def _percentages(weights: list[int]) -> list[Decimal]:
    total = sum(weights)
    pcts = [(Decimal(w) * 100 / total).quantize(Decimal("0.0001")) for w in weights]
    pcts[-1] += Decimal(100) - sum(pcts)
    return pcts


@st.composite
def scenarios(draw: st.DrawFn, *, allow_zero_price: bool = False) -> Scenario:
    share_mode = draw(st.sampled_from(ShareMode))
    symbols = draw(st.lists(st.sampled_from(POOL), min_size=1, max_size=5, unique=True))
    allocated = draw(st.lists(st.sampled_from(symbols), min_size=1, unique=True))
    weights = draw(st.lists(st.integers(1, 10), min_size=len(allocated), max_size=len(allocated)))
    price_cents = st.integers(100, 100_000)
    if allow_zero_price:
        price_cents = st.one_of(st.just(0), price_cents)
    prices = {s: Decimal(draw(price_cents)) / 100 for s in symbols}
    if share_mode is ShareMode.WHOLE:
        quantity = st.integers(0, 40).map(Decimal)
    else:
        quantity = st.integers(0, 400_000).map(lambda q: Decimal(q) / 10_000)
    holdings = [Holding(stock(s), draw(quantity)) for s in symbols]
    portfolio = Portfolio(
        id="prop",
        name="Property",
        currency="USD",
        share_mode=share_mode,
        cash=usd(Decimal(draw(st.integers(0, 1_000_000))) / 100),
        holdings=holdings,
        allocation=Allocation.from_pairs(zip(allocated, _percentages(weights), strict=True)),
    )
    return Scenario(
        portfolio=portfolio,
        prices={Symbol(s): snapshot(s, p) for s, p in prices.items()},
        mode=draw(st.sampled_from(RebalanceMode)),
        cash_to_invest=Decimal(draw(st.integers(0, 500_000))) / 100,
    )


@settings(max_examples=400, deadline=None)
@given(scenarios())
def test_invariants_hold_for_any_valid_portfolio(scenario: Scenario) -> None:
    plan = scenario.rebalance()

    assert_cash_invariant(plan)
    for order in plan.orders:
        assert order.quantity > 0
        assert order.amount.amount > 0
        if order.side is OrderSide.SELL:
            assert scenario.mode is RebalanceMode.FULL
            assert order.quantity <= scenario.portfolio.quantity_of(order.symbol)
        if scenario.portfolio.share_mode is ShareMode.WHOLE:
            assert order.quantity == order.quantity.to_integral_value()

    sides = [o.side for o in plan.orders]
    assert sides == sorted(sides, key=lambda s: s is OrderSide.BUY)


@settings(max_examples=400, deadline=None)
@given(scenarios())
def test_rebalancing_is_deterministic(scenario: Scenario) -> None:
    assert scenario.rebalance() == scenario.rebalance()


@settings(max_examples=400, deadline=None)
@given(scenarios())
def test_applying_the_plan_converges_to_zero_orders(scenario: Scenario) -> None:
    plan = scenario.rebalance()
    after = apply_plan(scenario.portfolio, plan)
    second = after.rebalance(scenario.prices, now=NOW, mode=scenario.mode)
    assert second.orders == []


@settings(max_examples=300, deadline=None)
@given(scenarios(allow_zero_price=True))
def test_zero_priced_symbols_never_trade(scenario: Scenario) -> None:
    plan = scenario.rebalance()
    assert_cash_invariant(plan)
    zero_priced = {s for s, snap in scenario.prices.items() if snap.price == 0}
    assert all(order.symbol not in zero_priced for order in plan.orders)
