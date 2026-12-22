-- One-time local setup. Run as a MySQL admin user, e.g.:
--   mysql -u root -p < scripts/setup-mysql.sql
-- Creates the application schema, an isolated test schema and a least-privilege user.

CREATE DATABASE IF NOT EXISTS portfolio_rebalancer
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE IF NOT EXISTS portfolio_rebalancer_test
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

CREATE USER IF NOT EXISTS 'portfolio'@'localhost' IDENTIFIED BY 'portfolio';
CREATE USER IF NOT EXISTS 'portfolio'@'127.0.0.1' IDENTIFIED BY 'portfolio';

GRANT ALL PRIVILEGES ON portfolio_rebalancer.* TO 'portfolio'@'localhost', 'portfolio'@'127.0.0.1';
GRANT ALL PRIVILEGES ON portfolio_rebalancer_test.* TO 'portfolio'@'localhost', 'portfolio'@'127.0.0.1';
FLUSH PRIVILEGES;
