"""SQLAlchemy 2.0 persistence models, deliberately separate from domain entities."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

MYSQL_TABLE_OPTIONS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_0900_ai_ci",
}
NOW_UTC = text("CURRENT_TIMESTAMP(6)")
NOW_UTC_ON_UPDATE = text("CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6)")


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    """UTC audit columns (the connection forces ``time_zone = '+00:00'``)."""

    created_at: Mapped[datetime] = mapped_column(
        DATETIME(fsp=6), server_default=NOW_UTC, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DATETIME(fsp=6), server_default=NOW_UTC_ON_UPDATE, nullable=False
    )


class PortfolioModel(TimestampMixin, Base):
    __tablename__ = "portfolios"
    __table_args__ = (
        CheckConstraint("share_mode IN ('FRACTIONAL','WHOLE')", name="ck_portfolios_share_mode"),
        CheckConstraint("currency IN ('USD','EUR','GBP')", name="ck_portfolios_currency"),
        CheckConstraint("cash >= 0", name="ck_portfolios_cash_non_negative"),
        CheckConstraint("allocation_version >= 0", name="ck_portfolios_allocation_version"),
        MYSQL_TABLE_OPTIONS,
    )

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False)
    share_mode: Mapped[str] = mapped_column(String(10), nullable=False)
    cash: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    allocation_version: Mapped[int] = mapped_column(Integer, nullable=False)

    holdings: Mapped[list[HoldingModel]] = relationship(
        back_populates="portfolio",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
        order_by="HoldingModel.symbol",
    )
    allocations: Mapped[list[AllocationModel]] = relationship(
        back_populates="portfolio",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
        order_by="AllocationModel.symbol",
    )


class HoldingModel(TimestampMixin, Base):
    __tablename__ = "portfolio_holdings"
    __table_args__ = (
        UniqueConstraint("portfolio_id", "symbol", name="uq_portfolio_holdings_symbol"),
        CheckConstraint("quantity > 0", name="ck_portfolio_holdings_quantity_positive"),
        CheckConstraint("asset_class IN ('STOCK')", name="ck_portfolio_holdings_asset_class"),
        MYSQL_TABLE_OPTIONS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    symbol: Mapped[str] = mapped_column(String(12), nullable=False)
    asset_class: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)

    portfolio: Mapped[PortfolioModel] = relationship(back_populates="holdings")


class AllocationModel(TimestampMixin, Base):
    __tablename__ = "portfolio_allocations"
    __table_args__ = (
        UniqueConstraint("portfolio_id", "symbol", name="uq_portfolio_allocations_symbol"),
        CheckConstraint(
            "percentage BETWEEN 0 AND 100", name="ck_portfolio_allocations_percentage_range"
        ),
        MYSQL_TABLE_OPTIONS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    symbol: Mapped[str] = mapped_column(String(12), nullable=False)
    percentage: Mapped[Decimal] = mapped_column(Numeric(9, 4), nullable=False)

    portfolio: Mapped[PortfolioModel] = relationship(back_populates="allocations")
