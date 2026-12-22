from datetime import timedelta
from decimal import Decimal

from app.api.dependencies import get_price_provider, get_rebalance_config, get_uow
from app.domain.money import Money
from app.domain.policies import KeepAsCashPolicy, ProportionalRedistributionPolicy
from app.domain.portfolio import Portfolio
from app.infrastructure.persistence.in_memory_unit_of_work import (
    InMemoryPortfolioStore,
    InMemoryUnitOfWork,
)
from app.infrastructure.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from app.infrastructure.pricing.in_memory_price_provider import InMemoryPriceProvider
from app.infrastructure.pricing.market_data_price_provider import MarketDataPriceProvider
from app.settings import Settings
from tests.fakes import FixedClock


def test_rebalance_config_comes_from_settings() -> None:
    config = get_rebalance_config(
        Settings(
            price_max_age_minutes=5,
            min_trade_amount=Decimal("2"),
            drift_tolerance_pct=Decimal("1.5"),
            zero_price_policy="KEEP_AS_CASH",
        )
    )
    assert config.max_price_age == timedelta(minutes=5)
    assert config.min_trade_amount == Decimal("2")
    assert config.drift_tolerance_pct == Decimal("1.5")
    assert isinstance(config.zero_price_policy, KeepAsCashPolicy)
    default = get_rebalance_config(Settings())
    assert isinstance(default.zero_price_policy, ProportionalRedistributionPolicy)


def test_price_provider_selection() -> None:
    clock = FixedClock()
    assert isinstance(get_price_provider(Settings(), clock), InMemoryPriceProvider)
    market = get_price_provider(
        Settings(price_provider="market_data", market_data_url="https://x"), clock
    )
    assert isinstance(market, MarketDataPriceProvider)


def test_persistence_backend_selection() -> None:
    assert isinstance(get_uow(Settings(persistence_backend="memory")), InMemoryUnitOfWork)
    assert isinstance(get_uow(Settings(persistence_backend="mysql")), SqlAlchemyUnitOfWork)


def test_cors_origins_are_split() -> None:
    settings = Settings(cors_origins="http://a, http://b ,")
    assert settings.cors_origin_list == ["http://a", "http://b"]


def test_in_memory_unit_of_work_only_persists_on_commit() -> None:
    store = InMemoryPortfolioStore()
    portfolio = Portfolio(id="p", name="P", currency="USD")
    with InMemoryUnitOfWork(store) as uow:
        uow.portfolios.add(portfolio)
        assert uow.portfolios.get("p") is not None
    assert store.portfolios == {}

    with InMemoryUnitOfWork(store) as uow:
        uow.portfolios.add(portfolio)
        uow.commit()
    with InMemoryUnitOfWork(store) as uow:
        stored = uow.portfolios.get("p")
        assert stored is not None
        stored.deposit(Money("5", "USD"))
        uow.portfolios.save(stored)
        uow.commit()
    with InMemoryUnitOfWork(store) as uow:
        assert [p.cash for p in uow.portfolios.list()] == [Money("5", "USD")]
