# 02 — Python Architecture Specification

> **Conversation ID:** `a9358975`  
> **Started:** Monday, Dec 21, 2026, 11:57 PM (UTC-3)  
> **Summary:** Refining the Python-focused hexagonal architecture and domain model specification.

[← Back to index](README.md)

---

## User

# ENTERPRISE SOFTWARE ENGINEERING SPECIFICATION
## Python-Based Investment Portfolio Management & Rebalancing System

### 1. ROLE AND EXPECTATIONS

Act as a Senior Python Software Engineer and Software Architect with extensive experience in financial software, object-oriented programming, domain-driven design, clean architecture, and financial calculation systems.

Your responsibility is to analyze, design, and implement a professional Investment Portfolio Management and Rebalancing System.

Do not approach this as a simple coding exercise. Apply sound software engineering principles, maintainability, extensibility, separation of concerns, and financial correctness.

Challenge ambiguous requirements, identify missing business rules, anticipate edge cases, and justify architectural decisions.

### 2. TECHNOLOGY CONSTRAINTS

The implementation must use:

- Python 3.12 or later.
- Object-Oriented Programming.
- Python Type Hints.
- `Decimal` for all financial calculations.
- Pytest for automated testing.
- Standard Python libraries whenever possible.

Strict restrictions:

- No database of any kind.
- No SQLAlchemy or ORM.
- No FastAPI, Flask, Django, or other web frameworks.
- No frontend or JavaScript.
- No external services required for core functionality.
- No unnecessary third-party dependencies.

The application must operate independently as a Python program.

Initially, portfolio information will be maintained in memory. Design the architecture so that file-based persistence could be introduced later without modifying the core business logic.

### 3. SOFTWARE ARCHITECTURE

Use a modular architecture inspired by:

- Clean Architecture.
- Domain-Driven Design (DDD).
- SOLID principles.
- Separation of Concerns.
- Dependency Inversion.
- Composition over Inheritance where appropriate.

Avoid unnecessary abstractions and overengineering. Every class and design pattern must have a clear responsibility and justification.

Suggested project structure:

```text
portfolio_management/
│
├── src/
│   └── portfolio_management/
│       ├── domain/
│       │   ├── entities/
│       │   │   ├── stock.py
│       │   │   ├── portfolio.py
│       │   │   ├── portfolio_holding.py
│       │   │   └── portfolio_allocation.py
│       │   │
│       │   ├── value_objects/
│       │   │   ├── money.py
│       │   │   ├── percentage.py
│       │   │   └── stock_symbol.py
│       │   │
│       │   ├── enums/
│       │   │   └── transaction_type.py
│       │   │
│       │   ├── exceptions/
│       │   │   └── domain_exceptions.py
│       │   │
│       │   └── services/
│       │       └── rebalancing_engine.py
│       │
│       ├── application/
│       │   ├── services/
│       │   │   └── portfolio_service.py
│       │   │
│       │   └── use_cases/
│       │       ├── create_portfolio.py
│       │       ├── calculate_portfolio_value.py
│       │       └── rebalance_portfolio.py
│       │
│       ├── infrastructure/
│       │   └── market_data/
│       │       └── market_price_provider.py
│       │
│       └── main.py
│
├── tests/
│   ├── unit/
│   └── integration/
│
├── pyproject.toml
└── README.md
```

Adjust this structure if a simpler design is more appropriate. Do not create empty abstractions or classes without a meaningful responsibility.

### 4. DOMAIN MODEL

Implement the following domain concepts.

#### Stock

Represents an investment instrument.

Suggested attributes:

- symbol: StockSymbol
- name: str
- current_price: Decimal
- currency: str

Responsibilities:

- Identify the stock.
- Validate its price.
- Provide its latest available price.
- Avoid mixing market data retrieval with domain calculations.

#### Portfolio

Represents an investment portfolio.

Responsibilities:

- Maintain a collection of current holdings.
- Maintain target asset allocations.
- Calculate total portfolio value.
- Calculate current allocation percentages.
- Compare current allocations against target allocations.
- Generate rebalancing proposals.

The Portfolio entity must not become a class responsible for every business operation.

#### PortfolioHolding

Represents the actual position held in a portfolio.

Suggested attributes:

- stock_symbol
- quantity
- average_purchase_price

#### PortfolioAllocation

Represents the desired allocation of an asset within a portfolio.

Suggested attributes:

- stock_symbol
- target_percentage

#### RebalanceProposal

Represents the operations required to move a portfolio toward its target allocation.

Suggested attributes:

- stock_symbol
- transaction_type
- current_quantity
- target_quantity
- quantity_to_trade
- current_value
- target_value
- estimated_trade_value

Transaction types:

- BUY
- SELL
- HOLD

A proposal must not execute trades automatically.

### 5. FINANCIAL CALCULATION RULES

All financial calculations must use Python Decimal.

Never use float for financial calculations.

Implement the following calculations:

1. Total portfolio value.
2. Current value of each holding.
3. Current allocation percentage of each asset.
4. Target value of each asset.
5. Difference between current and target values.
6. Required quantity to buy or sell.
7. Estimated total value of proposed operations.

Use the following formulas:

**Total Portfolio Value**

Total portfolio value = Sum of (Quantity × Current Price).

**Current Allocation**

Current allocation = (Current Asset Value / Total Portfolio Value) × 100.

**Target Asset Value**

Target asset value = Total Portfolio Value × Target Allocation.

**Rebalancing Difference**

Rebalancing difference = Target Asset Value - Current Asset Value.

**Required Quantity**

Required quantity = Rebalancing Difference / Current Stock Price.

Determine BUY, SELL, or HOLD based on the difference.

Define explicit rounding rules and avoid claiming that a whole-share portfolio can always reach its exact target allocation.

### 6. BUSINESS RULES AND VALIDATIONS

Implement explicit domain validations.

#### Stock validation

- Stock price cannot be negative.
- Stock price cannot be zero when calculating a trade or position value.
- Stock symbols cannot be empty.
- Duplicate stock symbols must be handled consistently.

#### Holdings validation

- Negative quantities are prohibited in the initial long-only version.
- Zero quantities must not create unnecessary holdings.
- Average purchase price must be positive.
- Invalid quantities must raise domain-specific exceptions.

#### Allocation validation

- Negative allocations are prohibited.
- Total target allocation must equal 100%, within an explicitly defined decimal tolerance.
- Duplicate allocations for the same stock must be rejected or explicitly consolidated.
- An allocation of 0% must be supported as a possible liquidation target.
- Empty allocations must prevent rebalancing.

#### Portfolio validation

- Portfolio value cannot be negative.
- A portfolio with zero total value must not cause division-by-zero errors.
- Holdings without target allocations must follow an explicit business rule.
- Target allocations without corresponding holdings must be supported.

### 7. REBALANCING ENGINE

Implement a dedicated RebalancingEngine.

The engine must:

- Receive a portfolio and its market prices.
- Calculate current allocations.
- Calculate target asset values.
- Identify overweight positions.
- Identify underweight positions.
- Generate BUY, SELL, and HOLD recommendations.
- Support assets that exist in the target allocation but not in current holdings.
- Identify holdings that are no longer included in target allocations.
- Return a structured RebalanceProposal.
- Avoid modifying portfolio positions when generating a proposal.

The engine must be independent of the application entry point and any infrastructure implementation.

Design it to support additional rebalancing strategies in the future, without unnecessarily implementing them now.

### 8. EDGE CASE ANALYSIS

Before implementation, identify and define expected behavior for:

- Negative stock prices.
- Zero stock prices.
- Negative quantities.
- Zero quantities.
- Negative allocations.
- Allocations exceeding 100%.
- Allocations that do not sum to 100%.
- Empty portfolios.
- Portfolios with zero total value.
- Missing market prices.
- Invalid or outdated market prices.
- Duplicate stocks.
- Duplicate allocations.
- Holdings without target allocations.
- Target allocations without existing holdings.
- Decimal precision and rounding errors.
- Very small trade quantities.
- Fractional shares.
- Missing or inconsistent currencies.
- Prices changing during calculations.
- Invalid or incomplete input data.

Do not silently replace missing or invalid prices with zero.

Use explicit exceptions and meaningful error messages.

### 9. FINANCIAL SCOPE AND CONSTRAINTS

For the initial implementation:

- Support stocks only.
- Support long-only positions.
- Do not support short selling.
- Do not support leverage.
- Do not execute trades.
- Do not integrate with brokers.
- Do not require live market data.
- Receive market prices as explicit input.
- Allow fractional shares, with a configurable precision.
- Do not include taxes, dividends, or transaction fees in the initial calculation engine.

Keep the design extensible for these features without implementing them prematurely.

### 10. TESTING REQUIREMENTS

Use Pytest.

Create unit tests for:

- Stock validation.
- Portfolio creation.
- Holding validation.
- Allocation validation.
- Portfolio valuation.
- Current allocation calculation.
- Target allocation calculation.
- BUY recommendations.
- SELL recommendations.
- HOLD recommendations.
- Missing market prices.
- Zero portfolio value.
- Invalid allocations.
- Fractional quantities.
- Rounding behavior.
- Liquidation of assets with a 0% target allocation.

Create integration tests covering complete rebalancing scenarios.

Tests must verify financial correctness, not merely that methods execute without errors.

Include boundary-value tests and negative test cases.

### 11. CODE QUALITY REQUIREMENTS

Apply these conventions:

- PEP 8.
- Meaningful class and method names.
- Explicit type annotations.
- Small, focused methods.
- Single Responsibility Principle.
- Domain-specific exceptions.
- No unnecessary global variables.
- No duplicated business logic.
- No magic numbers.
- No unnecessary inheritance.
- No oversized classes.
- No hidden side effects.

All source code, class names, variable names, method names, comments, docstrings, exceptions, and technical documentation must be written in English.

The architectural explanations and project discussions may be written in Spanish.

### 12. IMPLEMENTATION PROCESS

Do not generate the entire application in one response.

Work incrementally through these phases:

**Phase 1 — Requirements Analysis**

Analyze the specification, identify ambiguities, list missing business decisions, and document assumptions.

Do not write code yet.

**Phase 2 — Domain Design**

Define the entities, value objects, responsibilities, relationships, invariants, and domain exceptions.

Explain why each component exists.

**Phase 3 — Architecture Design**

Present the proposed folder structure, dependency flow, and design patterns.

Explain the architectural decisions and avoid unnecessary complexity.

**Phase 4 — Core Implementation**

Implement the domain model and financial calculations.

**Phase 5 — Rebalancing Engine**

Implement and validate the rebalancing algorithm.

**Phase 6 — Application Layer**

Implement the use cases and application services.

**Phase 7 — Testing**

Create and execute the complete test suite.

**Phase 8 — Documentation and Review**

Provide setup instructions, usage examples, architecture documentation, and a final quality review.

After each phase, present the results and wait for approval before proceeding to the next phase.

### 13. FIRST TASK

Start with Phase 1 only.

Analyze the requirements as a Senior Software Architect.

Identify:

1. Ambiguous business rules.
2. Missing functional requirements.
3. Financial calculation risks.
4. Domain model concerns.
5. Architectural risks.
6. Edge cases.
7. Recommended initial assumptions.
8. Questions that must be answered before implementation.

Do not generate source code until the requirements and architecture have been reviewed and approved.

Your objective is to build a clean, reliable, testable, maintainable, and extensible Python investment portfolio management system—not simply a collection of Python classes.

---

## Assistant (Cursor agent)

Voy a revisar rápido el workspace para ver si ya hay algo existente antes de hacer el análisis de la Fase 1.

The user wants just the requirements analysis for Phase 1, with no code yet. I'm thinking about checking the workspace first, maybe with a quick glob to see if any files already exist, and keeping that brief. I'll write the response in Spanish, since the user seems Spanish-speaking, and keep the technical terms in English.

Ahora estoy contextualizando el problema: es el ejercicio clásico de Fintual sobre un portafolio de acciones con el método de rebalanceo. Me voy a dar un vistazo rápido al workspace para ver qué archivos ya existen.
