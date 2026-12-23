# Portfolio Rebalancer

Solution to the Fintual engineering challenge:

> Construct a simple `Portfolio` class that has a collection of `Stock`s. Assume each `Stock` has a
> "Current Price" method that receives the last available price. The portfolio has an allocation
> (e.g. 40% META, 60% AAPL). Provide a portfolio `rebalance` method to know which stocks should be
> sold and which ones should be bought to have a balanced portfolio based on the allocation.

The core answer is [`backend/app/domain/portfolio.py`](backend/app/domain/portfolio.py): a pure,
framework-free `Portfolio.rebalance()` that returns a deterministic `RebalancePlan` (SELL and BUY
orders, warnings, skipped symbols and leftover cash). Around it there is a small full-stack product
(FastAPI + MySQL + Vue 3) so the logic can be exercised end to end, and an extensive test suite.

> **Guía de instalación y uso en español:** [GUIA_INSTALACION.md](GUIA_INSTALACION.md)

![Rebalance plan for a new 40/60 portfolio with $1,000](docs/images/rebalance-plan.png)

---

## Table of contents

1. [Quick start (no Docker)](#quick-start-no-docker)
2. [Repository structure](#repository-structure)
3. [How I approached it](#how-i-approached-it)
4. [The rebalancing algorithm](#the-rebalancing-algorithm)
5. [Worked examples](#worked-examples)
6. [Key decisions](#key-decisions)
7. [Architecture and patterns](#architecture-and-patterns)
8. [API](#api)
9. [Testing](#testing)
10. [Limitations and out of scope](#limitations-and-out-of-scope)
11. [Future work](#future-work)
12. [LLM usage](#llm-usage)

---

## Quick start (no Docker)

Requirements: Python 3.12+, Node 22+, and (optionally) a local MySQL 8.
Windows users run `./scripts/tasks.ps1 <task>`; Linux/macOS users run `make <task>`. Both expose the
same task names.

```powershell
./scripts/tasks.ps1 setup        # venv + pip install -e backend[dev] + npm ci + Playwright Chromium
```

### Option A — try it without a database

```powershell
./scripts/tasks.ps1 up-memory    # API on :8000 with in-memory persistence, UI on :5173
```

Open <http://localhost:5173>. Data lives in the API process and is lost on restart. Prices come
from a deterministic demo provider (`AAPL 200`, `META 350`, `MSFT 400`, `GOOGL 150`, `NVDA 120`,
`TSLA 250`).

### Option B — with MySQL 8

```powershell
Get-Content scripts/setup-mysql.sql | mysql -u root   # add -p if root has a password
# Creates both schemas and the `portfolio` user. If the `mysql` client is not on your PATH, run the
# same file from MySQL Workbench or any other client. Schema reference: docs/database/schema.sql
Copy-Item backend/.env.example backend/.env  # adjust DATABASE_URL if needed
./scripts/tasks.ps1 up                       # runs `alembic upgrade head`, then API + UI
```

The credentials in `setup-mysql.sql` / `.env.example` are local development placeholders; change
them for anything that is not your laptop. `.env` is git-ignored.

### Common tasks

| Task | What it runs |
|---|---|
| `test` | backend tests + domain coverage gate, frontend unit tests, Playwright E2E |
| `lint` | `ruff check`, `ruff format --check`, ESLint, Prettier |
| `typecheck` | `mypy --strict`, `vue-tsc` |
| `migrate` | `alembic upgrade head` |
| `format` | auto-fix lint and formatting |

Playwright starts its own isolated stack (API on :8001 with in-memory persistence, Vite on :5174);
stop any running `npm run dev` first, because Vite refuses to start a second dev server for the
same project.

---

## Repository structure

```text
backend/
  app/
    domain/          # pure Python: value objects, Portfolio, rebalance policies (no I/O)
    application/     # ports (repository, unit of work, prices, clock) + use cases
    infrastructure/  # SQLAlchemy models/mappers/repository/UoW, price providers, clock
    api/             # FastAPI routes, DTOs, dependency wiring, error handlers
  alembic/           # migrations (0001_initial_schema)
  tests/
    unit/            # domain (incl. Hypothesis properties) + application
    integration/     # HTTP API with fakes, MySQL persistence
    e2e/             # HTTP -> real MySQL
frontend/
  src/               # Vue 3 + TS: views, components, composables, Pinia store, services
  tests/unit/        # Vitest + Vue Test Utils
  tests/e2e/         # Playwright
scripts/             # tasks.ps1, setup-mysql.sql, export_llm_conversations.py
docs/                # screenshots, LLM conversations
```

---

## How I approached it

1. **Pin down the money semantics first.** A rebalance is only as correct as its rounding. Every
   amount is a `Decimal` (floats are rejected at the API boundary and inside the domain); money is
   rounded to cents with `ROUND_HALF_UP`, quantities to 8 decimals, percentages to 4.
2. **Make the domain pure.** `Portfolio.rebalance(snapshots, now, ...)` receives prices and time as
   arguments, so it is deterministic and testable without mocks. Fetching prices, persistence and
   HTTP are adapters around it.
3. **Write the invariants down before the code**, then encode them as property tests:
   - cash invariant: `cash_before + cash_to_invest + Σ sells − Σ buys == unallocated_cash` exactly;
   - `unallocated_cash >= 0` (never spend money you don't have);
   - convergence: applying the plan and rebalancing again yields no orders;
   - determinism: same input, same output, same order;
   - a zero-priced stock is never traded.
4. **Handle the edges explicitly instead of hoping**: empty portfolio, zero / negative / stale /
   missing prices, whole shares that cannot reach a target, orders too small to be worth placing,
   new money that should be invested without selling.
5. **Only then build outward**: use cases, API, persistence, UI, E2E.

---

## The rebalancing algorithm

`Portfolio.rebalance()` (documented step by step in the module docstring) does, in O(n + m) with a
single batched price lookup:

1. Validate the inputs: timezone-aware `now`, non-negative `cash_to_invest`, an allocation exists.
2. Validate every needed price: present, not negative, not in the future, not older than
   `max_price_age` (15 min by default), consistent symbol and currency.
3. Mark zero-priced symbols as untradeable (`ZERO_PRICE` warning); they contribute $0.
4. `base = cash + cash_to_invest + Σ quantity × price`. If `base == 0`, return an empty plan with
   `NO_FUNDS`.
5. Compute effective targets. With the default `ProportionalRedistributionPolicy` the weight of
   untradeable symbols is redistributed among the rest; `KeepAsCashPolicy` leaves it as cash.
6. Per symbol: `target = base × weight`, `diff = target − current`.
   - Held with a 0% target (removed from the allocation or set to 0) → `EXIT_POSITION`, always
     sells everything and is exempt from the thresholds below.
   - `|diff| < min_trade_amount` (default $1.00) → skipped `BELOW_MIN_TRADE`.
   - Drift below `drift_tolerance_pct` → skipped `BELOW_DRIFT_TOLERANCE`.
   - `INVEST_ONLY` mode ignores negative diffs (never sells).
7. Size orders with a strategy: `FractionalSizing` (quantity = amount / price, 8 decimals) or
   `WholeSharesSizing` (target quantity = `floor(target / price)`, never rounds a buy up, emits
   `BELOW_ONE_SHARE` when a target is smaller than one share).
8. Fund the buys with `cash + cash_to_invest + Σ sells`. If buys exceed the budget (e.g.
   `INVEST_ONLY`), scale them down proportionally; leftover cents go to the largest buy (fractional)
   or are used greedily one share at a time (whole).
9. Fractional mode absorbs the cent rounding residual in the largest order so 40/60 of $1,000 is
   exactly $400/$600.
10. Return orders sorted deterministically (all SELLs, then all BUYs, each by symbol) plus warnings,
    skipped symbols, `unallocated_cash`, `calculated_at` and `expires_at`.

```mermaid
flowchart LR
    UI[Vue 3 UI] -->|JSON, decimals as strings| API[FastAPI routes]
    API --> UC[CalculateRebalance use case]
    UC -->|one batched call| PP[(PriceProvider port)]
    UC -->|load| UOW[(UnitOfWork / Repository port)]
    UC --> P[Portfolio.rebalance]
    P --> ZP[ZeroPricePolicy]
    P --> SZ[SizingStrategy]
    P --> PLAN[RebalancePlan]
    PP -.adapter.-> IM[InMemory / MarketData provider]
    UOW -.adapter.-> SQL[SQLAlchemy + MySQL 8]
    UOW -.adapter.-> MEM[In-memory store]
```

---

## Worked examples

All of these are asserted by unit tests and, where noted, by the browser E2E suite.

**New portfolio, $1,000, META $350, AAPL $200, 40/60**

| Share mode | Orders | Unallocated |
|---|---|---|
| FRACTIONAL | BUY META 1.14285714 ($400.00), BUY AAPL 3 ($600.00) | $0.00 |
| WHOLE | BUY META 1 ($350.00), BUY AAPL 3 ($600.00) | $50.00 |

**Classic rebalance**: 6 META at $100 and 2 AAPL at $200 (total $1,000, actual 60/40, target
40/60) → SELL 2 META ($200), BUY 1 AAPL ($200). Cash is unchanged.

**Invest only**: an overweight position is never sold; the new cash is spread among underweight
symbols, scaled down to the available budget.

**Zero price**: a symbol priced at $0 gets a `ZERO_PRICE` warning and no orders; its target weight
is redistributed (or kept as cash, depending on policy).

**Invalid allocation (90/60)**: rejected by the domain (`INVALID_ALLOCATION`, HTTP 422) and the UI
disables "Guardar asignación" while the live total is not 100%.

---

## Key decisions

| Topic | Decision | Why |
|---|---|---|
| Numbers | `Decimal` everywhere, floats rejected | Binary floats cannot represent cents exactly |
| Money rounding | 2 decimals, `ROUND_HALF_UP` | Conventional for display/accounting amounts |
| Quantities / prices | 8 decimals | Fractional shares; matches `DECIMAL(20,8)` |
| Percentages | points 0–100, 4 decimals, sum = 100 ± 0.0001 | Readable for users, tolerant to input rounding |
| Currencies | USD, EUR, GBP; no mixing | Avoids silent FX conversion |
| Default share mode | FRACTIONAL | Matches how Fintual-like products invest |
| WHOLE mode | floor, never round a buy up | Never spend money the user doesn't have |
| Zero price | untradeable + redistribute (default) | A $0 quote is almost certainly bad data |
| Negative price | error (422) | Impossible for a stock; must not be "handled" |
| Stale price | error (409) after 15 min | A plan on stale prices is misleading |
| Minimum trade | $1.00, equality still trades | Avoids noise orders |
| Ordering | SELLs then BUYs, by symbol | Sells fund buys; deterministic output |
| Plan lifetime | `expires_at` = `calculated_at` + max price age | Plans are recommendations, not executions |
| API decimals | strings in JSON | No precision loss in JS clients |
| Persistence | MySQL 8 / InnoDB, `DECIMAL`, CHECKs | Database also defends the invariants |
| Docker | not used | Explicit requirement for this delivery |

---

## Architecture and patterns

Hexagonal architecture: the domain knows nothing about FastAPI, SQLAlchemy or HTTP; the
application layer defines ports; infrastructure implements them; the API wires everything with
FastAPI `Depends`.

| Pattern | Where |
|---|---|
| Value Objects (immutable) | `Money`, `Percentage`, `Symbol`, `PriceSnapshot`, `Allocation`, `Holding` |
| Aggregate root | `Portfolio` enforces its invariants on every command |
| Strategy | `ZeroPricePolicy` (proportional / keep as cash), `SizingStrategy` (fractional / whole) |
| Ports & Adapters | `PriceProvider`, `PortfolioRepository`, `UnitOfWork`, `Clock` |
| Repository + Unit of Work | SQLAlchemy and in-memory implementations |
| Data Mapper | `infrastructure/persistence/mappers.py` keeps ORM models out of the domain |
| Command / use case objects | one class per use case in `application/use_cases` |
| DTOs | Pydantic request/response schemas in `api/schemas.py` |
| Dependency injection | FastAPI `Depends`, overridden in tests |

Frontend: views → Pinia store → services (`apiClient`, `portfolioService`); reusable logic lives in
composables (`useAllocationForm`, `useRebalance`, `usePortfolio`, `formatMoney`). Decimal input
validation uses BigInt-scaled integers, never floats. UI copy is in Spanish; code is in English.

---

## API

Interactive docs at <http://127.0.0.1:8000/docs>.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | liveness |
| POST | `/portfolios` | create (`name`, `currency`, `share_mode`) |
| GET | `/portfolios` | list |
| GET | `/portfolios/{id}` | detail |
| PUT | `/portfolios/{id}/allocation` | replace target allocation |
| POST | `/portfolios/{id}/deposits` | add cash |
| PUT | `/portfolios/{id}/holdings/{symbol}` | set the held quantity (0 removes) |
| POST | `/portfolios/{id}/rebalances/calculate` | compute a plan (`mode`, `cash_to_invest`) |

Errors always look like `{"error": {"code": "...", "message": "..."}}`: 404 for unknown portfolios,
409 for missing allocation / missing or stale prices, 422 for validation and domain rule
violations, 500 with a generic message (details are only logged).

```bash
curl -X POST localhost:8000/portfolios/$ID/rebalances/calculate \
  -H 'Content-Type: application/json' -d '{"mode": "FULL"}'
```

---

## Testing

| Layer | Tooling | What it covers |
|---|---|---|
| Domain unit | pytest + Hypothesis | value objects, every rebalance rule and edge case, property tests |
| Application unit | pytest + fakes | use cases, price providers, composition/settings |
| API integration | FastAPI TestClient | every endpoint, status codes, error format, decimal serialization |
| Persistence integration | pytest + MySQL | round trip, no N+1, rollback, CHECK/unique constraints, cascade, migrations |
| Backend E2E | HTTP → MySQL | full flow through the real database |
| Frontend unit | Vitest + Vue Test Utils | composables, components, store |
| Browser E2E | Playwright | onboarding 40/60 → $400/$600, 90/60 blocked, WHOLE residual cash, INVEST_ONLY |

Latest local run (Windows, Python 3.13, Node 25):

- Backend: **231 passed, 0 skipped** against a local MySQL 8.4 (the 24 MySQL integration/E2E tests
  included; they skip with an explicit message only when the test database is unreachable).
  Domain coverage **98.59%** (gate: 95%).
- `ruff` and `mypy --strict` clean (53 source files).
- Frontend: 52 Vitest tests passed; ESLint, Prettier and `vue-tsc` clean; production build OK.
- Playwright: 4 passed (Chromium).

CI (`.github/workflows/ci.yml`) runs backend lint/typecheck/tests against MySQL 8 on Python 3.12,
frontend lint/typecheck/unit/build, and the Playwright suite.

---

## Limitations and out of scope

- **No order execution.** The plan is a recommendation; there is no broker integration, order
  routing, partial fills or settlement.
- **No fees or taxes.** A real rebalance should net commissions and consider tax lots (e.g. avoid
  realizing gains); here they are ignored.
- **No corporate actions.** Splits and dividends are not modeled; quantities are what the user set.
- **Prices**: the default provider returns fixed demo prices. `MarketDataPriceProvider` is a thin
  HTTP adapter with retries and caching, but no specific vendor is configured.
- **Single currency per portfolio**, no FX.
- **No authentication / multi-user**; the API is meant for local use.
- **Concurrency**: last write wins; `allocation_version` is tracked but not yet used for optimistic
  locking.
- In-memory persistence is process-local and only intended for demos and E2E tests.

## Future work

- Optimistic locking on `allocation_version` and idempotency keys for deposits.
- Fee-aware and tax-aware sizing strategies (they plug into `SizingStrategy`).
- Persist calculated plans and their execution status.
- A real market-data vendor with circuit breaking.
- Authentication and per-user portfolios.

---

## LLM usage

This project was built with an AI coding agent (Cursor). The conversations, including the prompt
engineering that produced the final specification, are indexed in
[`docs/llm-conversations/`](docs/llm-conversations/README.md).
