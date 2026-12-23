-- Portfolio Rebalancer — MySQL 8 schema (generated with `alembic upgrade head --sql`).
-- Source of truth: backend/alembic/versions/. Prefer `alembic upgrade head`; use this file only
-- to create the schema without Python, e.g.:
--   mysql -u portfolio -p portfolio_rebalancer < docs/database/schema.sql

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE TABLE portfolios (
    id CHAR(36) NOT NULL, 
    name VARCHAR(100) NOT NULL, 
    currency CHAR(3) NOT NULL, 
    share_mode VARCHAR(10) NOT NULL, 
    cash NUMERIC(18, 2) NOT NULL, 
    allocation_version INTEGER NOT NULL, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    PRIMARY KEY (id), 
    CONSTRAINT ck_portfolios_share_mode CHECK (share_mode IN ('FRACTIONAL','WHOLE')), 
    CONSTRAINT ck_portfolios_currency CHECK (currency IN ('USD','EUR','GBP')), 
    CONSTRAINT ck_portfolios_cash_non_negative CHECK (cash >= 0), 
    CONSTRAINT ck_portfolios_allocation_version CHECK (allocation_version >= 0)
)ENGINE=InnoDB CHARSET=utf8mb4 COLLATE utf8mb4_0900_ai_ci;

CREATE TABLE portfolio_holdings (
    id BIGINT NOT NULL AUTO_INCREMENT, 
    portfolio_id CHAR(36) NOT NULL, 
    symbol VARCHAR(12) NOT NULL, 
    asset_class VARCHAR(10) NOT NULL, 
    quantity NUMERIC(20, 8) NOT NULL, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    PRIMARY KEY (id), 
    CONSTRAINT uq_portfolio_holdings_symbol UNIQUE (portfolio_id, symbol), 
    CONSTRAINT ck_portfolio_holdings_quantity_positive CHECK (quantity > 0), 
    CONSTRAINT ck_portfolio_holdings_asset_class CHECK (asset_class IN ('STOCK')), 
    FOREIGN KEY(portfolio_id) REFERENCES portfolios (id) ON DELETE CASCADE
)ENGINE=InnoDB CHARSET=utf8mb4 COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_portfolio_holdings_portfolio_id ON portfolio_holdings (portfolio_id);

CREATE TABLE portfolio_allocations (
    id BIGINT NOT NULL AUTO_INCREMENT, 
    portfolio_id CHAR(36) NOT NULL, 
    symbol VARCHAR(12) NOT NULL, 
    percentage NUMERIC(9, 4) NOT NULL, 
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), 
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6), 
    PRIMARY KEY (id), 
    CONSTRAINT uq_portfolio_allocations_symbol UNIQUE (portfolio_id, symbol), 
    CONSTRAINT ck_portfolio_allocations_percentage_range CHECK (percentage BETWEEN 0 AND 100), 
    FOREIGN KEY(portfolio_id) REFERENCES portfolios (id) ON DELETE CASCADE
)ENGINE=InnoDB CHARSET=utf8mb4 COLLATE utf8mb4_0900_ai_ci;

CREATE INDEX ix_portfolio_allocations_portfolio_id ON portfolio_allocations (portfolio_id);

INSERT INTO alembic_version (version_num) VALUES ('0001');
