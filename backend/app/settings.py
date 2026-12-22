from decimal import Decimal
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration read from environment variables (or ``backend/.env``)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    persistence_backend: Literal["mysql", "memory"] = "mysql"
    database_url: str = (
        "mysql+pymysql://portfolio:portfolio@127.0.0.1:3306/portfolio_rebalancer?charset=utf8mb4"
    )
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    log_level: str = "INFO"

    price_provider: Literal["in_memory", "market_data"] = "in_memory"
    market_data_url: str = ""
    market_data_api_key: str = ""

    price_max_age_minutes: int = 15
    min_trade_amount: Decimal = Decimal("1.00")
    drift_tolerance_pct: Decimal = Decimal("0")
    zero_price_policy: Literal["PROPORTIONAL", "KEEP_AS_CASH"] = "PROPORTIONAL"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
