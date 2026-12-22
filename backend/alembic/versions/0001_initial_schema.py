"""Initial schema: portfolios, holdings and allocations.

Revision ID: 0001
Revises:
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE_OPTIONS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_0900_ai_ci",
}


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column(
            "created_at",
            mysql.DATETIME(fsp=6),
            server_default=sa.text("CURRENT_TIMESTAMP(6)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            mysql.DATETIME(fsp=6),
            server_default=sa.text("CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6)"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    op.create_table(
        "portfolios",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("currency", sa.CHAR(3), nullable=False),
        sa.Column("share_mode", sa.String(10), nullable=False),
        sa.Column("cash", sa.Numeric(18, 2), nullable=False),
        sa.Column("allocation_version", sa.Integer(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint(
            "share_mode IN ('FRACTIONAL','WHOLE')", name="ck_portfolios_share_mode"
        ),
        sa.CheckConstraint("currency IN ('USD','EUR','GBP')", name="ck_portfolios_currency"),
        sa.CheckConstraint("cash >= 0", name="ck_portfolios_cash_non_negative"),
        sa.CheckConstraint(
            "allocation_version >= 0", name="ck_portfolios_allocation_version"
        ),
        **TABLE_OPTIONS,
    )
    op.create_table(
        "portfolio_holdings",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "portfolio_id",
            sa.CHAR(36),
            sa.ForeignKey("portfolios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("symbol", sa.String(12), nullable=False),
        sa.Column("asset_class", sa.String(10), nullable=False),
        sa.Column("quantity", sa.Numeric(20, 8), nullable=False),
        *_timestamps(),
        sa.UniqueConstraint("portfolio_id", "symbol", name="uq_portfolio_holdings_symbol"),
        sa.CheckConstraint("quantity > 0", name="ck_portfolio_holdings_quantity_positive"),
        sa.CheckConstraint(
            "asset_class IN ('STOCK')", name="ck_portfolio_holdings_asset_class"
        ),
        **TABLE_OPTIONS,
    )
    op.create_index(
        "ix_portfolio_holdings_portfolio_id", "portfolio_holdings", ["portfolio_id"]
    )
    op.create_table(
        "portfolio_allocations",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "portfolio_id",
            sa.CHAR(36),
            sa.ForeignKey("portfolios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("symbol", sa.String(12), nullable=False),
        sa.Column("percentage", sa.Numeric(9, 4), nullable=False),
        *_timestamps(),
        sa.UniqueConstraint(
            "portfolio_id", "symbol", name="uq_portfolio_allocations_symbol"
        ),
        sa.CheckConstraint(
            "percentage BETWEEN 0 AND 100", name="ck_portfolio_allocations_percentage_range"
        ),
        **TABLE_OPTIONS,
    )
    op.create_index(
        "ix_portfolio_allocations_portfolio_id", "portfolio_allocations", ["portfolio_id"]
    )


def downgrade() -> None:
    op.drop_table("portfolio_allocations")
    op.drop_table("portfolio_holdings")
    op.drop_table("portfolios")
