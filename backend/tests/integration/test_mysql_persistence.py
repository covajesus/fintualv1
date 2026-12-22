from decimal import Decimal

import pytest
from sqlalchemy import Engine, event, inspect, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.application.errors import PortfolioNotFoundError
from app.domain.allocation import Allocation
from app.domain.money import Money
from app.domain.portfolio import Portfolio
from app.domain.rebalance_plan import ShareMode
from app.domain.stock import Stock
from app.domain.symbol import Symbol
from app.infrastructure.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from tests.conftest import alembic_config, drop_everything, resolve_test_database_url

pytestmark = pytest.mark.integration


def make_portfolio(
    pid: str = "11111111-1111-1111-1111-111111111111", **kwargs: object
) -> Portfolio:
    portfolio = Portfolio(id=pid, name="Growth", currency="USD", **kwargs)  # type: ignore[arg-type]
    portfolio.deposit(Money("1000.10", "USD"))
    portfolio.upsert_holding(Stock(Symbol("META"), "USD"), "6")
    portfolio.upsert_holding(Stock(Symbol("AAPL"), "USD"), "2")
    portfolio.set_allocation(Allocation.from_pairs([("META", "40"), ("AAPL", "60")]))
    return portfolio


def add(factory: sessionmaker[Session], portfolio: Portfolio) -> None:
    with SqlAlchemyUnitOfWork(factory) as uow:
        uow.portfolios.add(portfolio)
        uow.commit()


def load(factory: sessionmaker[Session], pid: str) -> Portfolio | None:
    with SqlAlchemyUnitOfWork(factory) as uow:
        return uow.portfolios.get(pid)


class TestRepository:
    @pytest.mark.parametrize("share_mode", list(ShareMode))
    def test_round_trip(
        self, session_factory: sessionmaker[Session], share_mode: ShareMode
    ) -> None:
        original = make_portfolio(share_mode=share_mode)
        add(session_factory, original)
        loaded = load(session_factory, original.id)
        assert loaded is not None
        assert loaded.share_mode is share_mode
        assert loaded.cash == Money("1000.10", "USD")
        assert {str(s): h.quantity for s, h in loaded.holdings.items()} == {
            "AAPL": Decimal("2"),
            "META": Decimal("6"),
        }
        assert loaded.allocation == original.allocation
        assert loaded.allocation_version == 1

    def test_portfolio_without_allocation_stays_absent(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        add(session_factory, Portfolio(id="p-empty", name="Empty", currency="GBP"))
        loaded = load(session_factory, "p-empty")
        assert loaded is not None
        assert loaded.allocation is None
        assert loaded.holdings == {}

    def test_save_syncs_children_and_version(self, session_factory: sessionmaker[Session]) -> None:
        portfolio = make_portfolio()
        add(session_factory, portfolio)
        with SqlAlchemyUnitOfWork(session_factory) as uow:
            stored = uow.portfolios.get(portfolio.id)
            assert stored is not None
            stored.upsert_holding(Stock(Symbol("META"), "USD"), "0")
            stored.upsert_holding(Stock(Symbol("AAPL"), "USD"), "2.12345678")
            stored.upsert_holding(Stock(Symbol("MSFT"), "USD"), "1")
            stored.set_allocation(Allocation.from_pairs([("AAPL", "33.3333"), ("MSFT", "66.6667")]))
            uow.portfolios.save(stored)
            uow.commit()
        loaded = load(session_factory, portfolio.id)
        assert loaded is not None
        assert {str(s): h.quantity for s, h in loaded.holdings.items()} == {
            "AAPL": Decimal("2.12345678"),
            "MSFT": Decimal("1"),
        }
        assert loaded.allocation is not None
        assert {str(s) for s in loaded.allocation.symbols} == {"AAPL", "MSFT"}
        assert loaded.allocation_version == 2

    def test_save_unknown_portfolio(self, session_factory: sessionmaker[Session]) -> None:
        with SqlAlchemyUnitOfWork(session_factory) as uow, pytest.raises(PortfolioNotFoundError):
            uow.portfolios.save(make_portfolio("missing"))

    def test_list_loads_children_without_n_plus_one(
        self, session_factory: sessionmaker[Session], mysql_engine: Engine
    ) -> None:
        for i in range(5):
            add(session_factory, make_portfolio(f"p-{i}"))
        statements: list[str] = []

        def count(*args: object) -> None:
            statements.append(str(args[2]))

        event.listen(mysql_engine, "before_cursor_execute", count)
        try:
            with SqlAlchemyUnitOfWork(session_factory) as uow:
                portfolios = uow.portfolios.list()
        finally:
            event.remove(mysql_engine, "before_cursor_execute", count)
        assert len(portfolios) == 5
        assert all(len(p.holdings) == 2 for p in portfolios)
        selects = [s for s in statements if s.lstrip().upper().startswith("SELECT")]
        assert len(selects) == 3


class TestUnitOfWork:
    def test_changes_without_commit_are_rolled_back(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        portfolio = make_portfolio()
        add(session_factory, portfolio)
        with SqlAlchemyUnitOfWork(session_factory) as uow:
            stored = uow.portfolios.get(portfolio.id)
            assert stored is not None
            stored.deposit(Money("5", "USD"))
            uow.portfolios.save(stored)
        loaded = load(session_factory, portfolio.id)
        assert loaded is not None
        assert loaded.cash == Money("1000.10", "USD")

    def test_exception_rolls_back(self, session_factory: sessionmaker[Session]) -> None:
        def failing_use_case() -> None:
            with SqlAlchemyUnitOfWork(session_factory) as uow:
                uow.portfolios.add(make_portfolio("p-boom"))
                raise RuntimeError("boom")

        with pytest.raises(RuntimeError):
            failing_use_case()
        assert load(session_factory, "p-boom") is None


class TestSchemaConstraints:
    def insert_portfolio(self, engine: Engine, **overrides: object) -> None:
        values = {
            "id": "c-1",
            "name": "x",
            "currency": "USD",
            "share_mode": "FRACTIONAL",
            "cash": 0,
            "allocation_version": 0,
        } | overrides
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO portfolios (id, name, currency, share_mode, cash, "
                    "allocation_version) VALUES (:id, :name, :currency, :share_mode, :cash, "
                    ":allocation_version)"
                ),
                values,
            )

    @pytest.mark.parametrize(
        "overrides",
        [
            {"share_mode": "HALF"},
            {"currency": "CLP"},
            {"cash": -1},
            {"allocation_version": -1},
        ],
    )
    def test_portfolio_checks(
        self,
        session_factory: sessionmaker[Session],
        mysql_engine: Engine,
        overrides: dict[str, object],
    ) -> None:
        with pytest.raises((IntegrityError, OperationalError)):
            self.insert_portfolio(mysql_engine, **overrides)

    @pytest.mark.parametrize(
        "sql",
        [
            "INSERT INTO portfolio_holdings (portfolio_id, symbol, asset_class, quantity) "
            "VALUES ('c-1', 'AAPL', 'STOCK', 0)",
            "INSERT INTO portfolio_holdings (portfolio_id, symbol, asset_class, quantity) "
            "VALUES ('c-1', 'AAPL', 'BOND', 1)",
            "INSERT INTO portfolio_allocations (portfolio_id, symbol, percentage) "
            "VALUES ('c-1', 'AAPL', 100.0001)",
            "INSERT INTO portfolio_allocations (portfolio_id, symbol, percentage) "
            "VALUES ('c-1', 'AAPL', -1)",
            "INSERT INTO portfolio_holdings (portfolio_id, symbol, asset_class, quantity) "
            "VALUES ('missing', 'AAPL', 'STOCK', 1)",
        ],
    )
    def test_child_checks(
        self, session_factory: sessionmaker[Session], mysql_engine: Engine, sql: str
    ) -> None:
        self.insert_portfolio(mysql_engine)
        with pytest.raises((IntegrityError, OperationalError)), mysql_engine.begin() as conn:
            conn.execute(text(sql))

    @pytest.mark.parametrize("table", ["portfolio_holdings", "portfolio_allocations"])
    def test_unique_symbol_per_portfolio(
        self, session_factory: sessionmaker[Session], mysql_engine: Engine, table: str
    ) -> None:
        self.insert_portfolio(mysql_engine)
        column, value = (
            ("asset_class, quantity", "'STOCK', 1")
            if table == "portfolio_holdings"
            else ("percentage", "50")
        )
        sql = text(
            f"INSERT INTO {table} (portfolio_id, symbol, {column}) VALUES ('c-1', 'AAPL', {value})"
        )
        with mysql_engine.begin() as conn:
            conn.execute(sql)
        with pytest.raises(IntegrityError), mysql_engine.begin() as conn:
            conn.execute(sql)

    def test_delete_cascades(
        self, session_factory: sessionmaker[Session], mysql_engine: Engine
    ) -> None:
        add(session_factory, make_portfolio("p-cascade"))
        with mysql_engine.begin() as conn:
            conn.execute(text("DELETE FROM portfolios WHERE id = 'p-cascade'"))
            holdings = conn.execute(text("SELECT COUNT(*) FROM portfolio_holdings")).scalar()
            allocations = conn.execute(text("SELECT COUNT(*) FROM portfolio_allocations")).scalar()
        assert (holdings, allocations) == (0, 0)

    def test_timestamps_are_filled(
        self, session_factory: sessionmaker[Session], mysql_engine: Engine
    ) -> None:
        add(session_factory, make_portfolio("p-ts"))
        with mysql_engine.begin() as conn:
            row = conn.execute(
                text("SELECT created_at, updated_at FROM portfolios WHERE id = 'p-ts'")
            ).one()
        assert row.created_at is not None
        assert row.updated_at is not None


def test_migrations_run_cleanly_from_scratch(mysql_engine: Engine) -> None:
    config = alembic_config(resolve_test_database_url())
    command.downgrade(config, "base")
    assert set(inspect(mysql_engine).get_table_names()) == {"alembic_version"}
    drop_everything(mysql_engine)
    command.upgrade(config, "head")
    tables = set(inspect(mysql_engine).get_table_names())
    assert {"portfolios", "portfolio_holdings", "portfolio_allocations"} <= tables
    indexes = {i["name"] for i in inspect(mysql_engine).get_indexes("portfolio_holdings")}
    assert "ix_portfolio_holdings_portfolio_id" in indexes
