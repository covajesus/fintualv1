"""Shared fixtures for tests that need the real MySQL database.

They run against ``TEST_DATABASE_URL`` (an isolated, disposable schema). The
schema is rebuilt from scratch with Alembic once per session, and every test
starts with empty tables. If MySQL is not reachable those tests are skipped and
reported as such, never silently passed.
"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    build_engine,
    build_session_factory,
)

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_TEST_URL = (
    "mysql+pymysql://portfolio:portfolio@127.0.0.1:3306/portfolio_rebalancer_test?charset=utf8mb4"
)


def resolve_test_database_url() -> str:
    return os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_URL)


def alembic_config(url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.attributes["database_url"] = url
    return config


def drop_everything(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in inspect(conn).get_table_names():
            conn.execute(text(f"DROP TABLE `{table}`"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))


@pytest.fixture(scope="session")
def mysql_engine() -> Iterator[Engine]:
    url = resolve_test_database_url()
    engine = build_engine(url)
    try:
        engine.connect().close()
    except OperationalError as exc:
        pytest.skip(f"MySQL test database not reachable ({exc.orig}); set TEST_DATABASE_URL")
    drop_everything(engine)
    command.upgrade(alembic_config(url), "head")
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(mysql_engine: Engine) -> sessionmaker[Session]:
    with mysql_engine.begin() as conn:
        conn.execute(text("DELETE FROM portfolios"))
    return build_session_factory(mysql_engine)
