"""Composition root: wires ports to adapters through FastAPI ``Depends``.

Tests override ``get_uow``, ``get_price_provider`` or ``get_clock`` with fakes.
"""

from datetime import timedelta
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session, sessionmaker

from app.application.ports.clock import Clock
from app.application.ports.price_provider import PriceProvider
from app.application.ports.unit_of_work import UnitOfWork
from app.application.use_cases.calculate_rebalance import CalculateRebalance
from app.application.use_cases.create_portfolio import CreatePortfolio
from app.application.use_cases.deposit_cash import DepositCash
from app.application.use_cases.queries import GetPortfolio, ListPortfolios
from app.application.use_cases.set_allocation import SetAllocation
from app.application.use_cases.upsert_holding import UpsertHolding
from app.domain.policies import KeepAsCashPolicy, ProportionalRedistributionPolicy
from app.domain.rebalance_config import RebalanceConfig
from app.infrastructure.clock import SystemClock
from app.infrastructure.persistence.in_memory_unit_of_work import (
    InMemoryPortfolioStore,
    InMemoryUnitOfWork,
)
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SqlAlchemyUnitOfWork,
    build_engine,
    build_session_factory,
)
from app.infrastructure.pricing.in_memory_price_provider import InMemoryPriceProvider
from app.infrastructure.pricing.market_data_price_provider import MarketDataPriceProvider
from app.settings import Settings, get_settings


@lru_cache
def _session_factory(database_url: str) -> sessionmaker[Session]:
    return build_session_factory(build_engine(database_url))


@lru_cache
def _memory_store() -> InMemoryPortfolioStore:
    return InMemoryPortfolioStore()


def get_uow(settings: Annotated[Settings, Depends(get_settings)]) -> UnitOfWork:
    if settings.persistence_backend == "memory":
        return InMemoryUnitOfWork(_memory_store())
    return SqlAlchemyUnitOfWork(_session_factory(settings.database_url))


def get_clock() -> Clock:
    return SystemClock()


def get_price_provider(
    settings: Annotated[Settings, Depends(get_settings)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> PriceProvider:
    if settings.price_provider == "market_data":
        return MarketDataPriceProvider(
            settings.market_data_url, clock, api_key=settings.market_data_api_key
        )
    return InMemoryPriceProvider(clock)


def get_rebalance_config(settings: Annotated[Settings, Depends(get_settings)]) -> RebalanceConfig:
    policy = (
        KeepAsCashPolicy()
        if settings.zero_price_policy == "KEEP_AS_CASH"
        else ProportionalRedistributionPolicy()
    )
    return RebalanceConfig(
        max_price_age=timedelta(minutes=settings.price_max_age_minutes),
        min_trade_amount=settings.min_trade_amount,
        drift_tolerance_pct=settings.drift_tolerance_pct,
        zero_price_policy=policy,
    )


Uow = Annotated[UnitOfWork, Depends(get_uow)]


def create_portfolio_uc(uow: Uow) -> CreatePortfolio:
    return CreatePortfolio(uow)


def get_portfolio_uc(uow: Uow) -> GetPortfolio:
    return GetPortfolio(uow)


def list_portfolios_uc(uow: Uow) -> ListPortfolios:
    return ListPortfolios(uow)


def set_allocation_uc(uow: Uow) -> SetAllocation:
    return SetAllocation(uow)


def deposit_cash_uc(uow: Uow) -> DepositCash:
    return DepositCash(uow)


def upsert_holding_uc(uow: Uow) -> UpsertHolding:
    return UpsertHolding(uow)


def calculate_rebalance_uc(
    uow: Uow,
    prices: Annotated[PriceProvider, Depends(get_price_provider)],
    clock: Annotated[Clock, Depends(get_clock)],
    config: Annotated[RebalanceConfig, Depends(get_rebalance_config)],
) -> CalculateRebalance:
    return CalculateRebalance(uow, prices, clock, config)
