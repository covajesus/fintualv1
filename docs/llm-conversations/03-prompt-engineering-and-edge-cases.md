# 03 — Prompt Engineering & Financial Edge Cases

> **Conversation ID:** `9b140ac4`  
> **Started:** Tuesday, Dec 22, 2026, 12:01 AM (UTC-3)  
> **Summary:** Refining the final prompt and clarifying negative values, zero prices, and initial state.

[← Back to index](README.md)

---

## User

Ayúdame a redactar un prompt profesional para implementar esta solución utilizando patrones de diseño, principios SOLID, MySQL, FastAPI, Vue 3 con Composition API, Pinia, pruebas unitarias, de componentes y E2E, Prettier, etc.

Enunciado del desafío:

You’re building a portfolio management module, part of a personal investments and trading app
Construct a simple Portfolio class that has a collection of Stocks. Assume each Stock has a “Current Price” method that receives the last available price. Also, the Portfolio class has a collection of “allocated” Stocks that represents the distribution of the Stocks the Portfolio is aiming (i.e. 40% META, 60% APPL)
Provide a portfolio rebalance method to know which Stocks should be sold and which ones should be bought to have a balanced Portfolio based on the portfolio’s allocation
Add documentation/comments to understand your thinking process and solution
Important: If you use LLMs that’s ok, but you must share the conversations

---

## Assistant (Cursor agent)

Aquí tienes un prompt listo para copiar y pegar. Antes, un consejo: Fintual suele valorar más la **claridad y la simplicidad** que la cantidad de tecnologías. Por eso el prompt pone el **dominio puro (la clase `Portfolio` y `rebalance`)** en el centro, bien testeado y documentado. FastAPI, MySQL y Vue 3 quedan como capas encima, sin que el dominio dependa de ellas. Así cumples el enunciado y a la vez muestras nivel full-stack.

---

```markdown
# ROL
Actúa como un Senior Software Engineer / Tech Lead con experiencia en fintech,
arquitectura limpia, principios SOLID, patrones de diseño y testing. Escribes
código de producción claro, simple y bien documentado. Priorizas la legibilidad
por sobre la sofisticación innecesaria (KISS, YAGNI).

# CONTEXTO
Estoy postulando a Fintual. Debo entregar un repositorio público en GitHub que
resuelva este desafío (enunciado original):

> You're building a portfolio management module, part of a personal investments
> and trading app.
> - Construct a simple Portfolio class that has a collection of Stocks. Assume
>   each Stock has a "Current Price" method that receives the last available price.
> - The Portfolio class has a collection of "allocated" Stocks that represents
>   the distribution of the Stocks the Portfolio is aiming (i.e. 40% META, 60% AAPL).
> - Provide a portfolio rebalance method to know which Stocks should be sold and
>   which ones should be bought to have a balanced Portfolio based on the
>   portfolio's allocation.
> - Add documentation/comments to understand your thinking process and solution.
> - If you use LLMs that's ok, but you must share the conversations.

# OBJETIVO
Construir un monorepo con:
1. **Núcleo de dominio puro en Python** (sin dependencias de frameworks): la
   respuesta principal al desafío.
2. **API REST con FastAPI** que exponga el dominio.
3. **Persistencia en MySQL** detrás de una abstracción (Repository).
4. **Frontend en Vue 3** (Composition API + Pinia) para crear un portafolio,
   definir la asignación objetivo y ver las órdenes de rebalanceo.

# REGLAS DE DOMINIO (implementar con precisión)
- `Stock`: `symbol` (ticker) y `current_price() -> Decimal`. El precio viene de
  un `PriceProvider` inyectado (interfaz), para no acoplar el dominio a una
  fuente de precios concreta.
- `Holding` / posición: acción + cantidad de unidades (`Decimal`, se permiten
  fracciones; documentar esta decisión).
- `Portfolio`:
  - `holdings`: colección de posiciones actuales.
  - `allocation`: mapa `symbol -> porcentaje objetivo`.
  - `total_value()`: suma de `quantity * current_price`.
  - `rebalance() -> list[RebalanceOrder]`: para cada acción, calcula
    `target_value = total_value * target_pct`,
    `diff = target_value - current_value`, y devuelve órdenes
    `BUY` / `SELL` con cantidad de unidades y monto.
- Invariantes y validaciones (con excepciones de dominio propias):
  - La asignación debe sumar exactamente 100% (tolerancia documentada).
  - No se permiten porcentajes negativos ni precios <= 0.
  - Acciones en cartera que **no** están en la asignación se venden por completo.
  - Acciones en la asignación que **no** están en cartera se compran.
  - Portafolio vacío o con valor total 0: comportamiento explícito y testeado.
  - Usar `Decimal` (nunca `float`) para dinero; redondeo documentado.
  - Umbral opcional de tolerancia (por ejemplo, ignorar diferencias < $1) para
    evitar órdenes insignificantes.
- El rebalanceo es **neutral en caja**: la suma de compras ≈ la suma de ventas.
  Agregar un test que lo verifique.

# ARQUITECTURA Y PATRONES
Arquitectura hexagonal / Clean Architecture:

backend/
  app/
    domain/          # Entidades, value objects, excepciones, interfaces (puertos)
    application/     # Casos de uso / servicios (RebalancePortfolioUseCase, etc.)
    infrastructure/  # MySQL (SQLAlchemy 2.0), repositorios, price providers
    api/             # Routers FastAPI, schemas Pydantic v2 (DTOs), dependencias
  tests/
    unit/ integration/ e2e/
frontend/
  src/
    components/ views/ stores/ (Pinia) composables/ services/ (cliente API) types/
  tests/
    unit/ (Vitest + Vue Test Utils) e2e/ (Playwright)

Aplicar y justificar en el README (brevemente, solo donde aporte valor):
- **SOLID**:
  - SRP: `Portfolio` calcula, el repositorio persiste, el router expone.
  - OCP: la estrategia de rebalanceo es intercambiable.
  - LSP: cualquier `PriceProvider` sustituye a otro.
  - ISP: interfaces pequeñas.
  - DIP: el dominio depende de abstracciones.
- **Strategy**: `RebalanceStrategy` (por ejemplo, `ExactRebalanceStrategy`,
  `ThresholdRebalanceStrategy`).
- **Repository**: `PortfolioRepository` (puerto) + `MySQLPortfolioRepository`.
- **Unit of Work** para transacciones.
- **Dependency Injection** vía `Depends` de FastAPI.
- **DTOs** (Pydantic) separados de las entidades de dominio.
- **Value Objects** inmutables: `Money`, `Percentage`, `Symbol`.
- `InMemoryPriceProvider` para tests y demo (sin APIs externas obligatorias).

# STACK Y CALIDAD
Backend:
- Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic (migraciones).
- MySQL 8 con InnoDB, `DECIMAL(18,6)` para montos y precios, y FKs e índices.
- Calidad: pytest, pytest-cov (cobertura de dominio ≥ 95%), Ruff (lint + format), mypy (strict).

Frontend:
- Vue 3 + Vite + TypeScript, `<script setup>`, Composition API, Pinia, Vue Router.
- Formulario de asignación que valide que la suma sea 100%.
- Tabla de holdings y tabla de órdenes de rebalanceo (BUY en verde, SELL en rojo).
- Estados de carga, error y vacío.
- Calidad: ESLint + Prettier, Vitest + Vue Test Utils (tests unitarios de
  componentes y stores) y Playwright (E2E del flujo completo).

DevOps:
- `docker-compose.yml` (mysql, backend, frontend): levantar todo con un comando.
- GitHub Actions: lint, typecheck, tests backend y tests frontend en cada push.
- `.env.example`, `Makefile` o scripts (`make test`, `make up`).
- pre-commit hooks (Ruff, Prettier).

# TESTING (obligatorio)
- **Unit (dominio)**: casos del enunciado (40% META / 60% AAPL), acción fuera
  de la asignación, acción nueva, portafolio ya balanceado (sin órdenes),
  asignación inválida, precios inválidos, redondeo y neutralidad de caja.
  Usar tests parametrizados.
- **Integration**: repositorio contra MySQL (testcontainers o una base de test
  aislada) y endpoints con `TestClient`.
- **Frontend unit**: componentes (formulario, tablas) y store de Pinia con API mockeada.
- **E2E**: crear portafolio → definir asignación → ver órdenes de rebalanceo.

# DOCUMENTACIÓN (clave para la evaluación)
- `README.md` con:
  - Resumen del problema y de la solución.
  - Cómo correrlo y testearlo.
  - Diagrama de arquitectura (Mermaid).
  - **Proceso de pensamiento**: supuestos, decisiones y trade-offs (fracciones
    vs. enteros, `Decimal`, umbral, por qué Strategy, qué se dejó fuera a propósito).
  - Ejemplo numérico paso a paso del rebalanceo.
  - Mejoras futuras: comisiones, impuestos, lotes mínimos y precios en tiempo real.
- Docstrings en el dominio que expliquen el *por qué*, no el *qué*.
- OpenAPI/Swagger automático de FastAPI con ejemplos.
- Carpeta `docs/llm-conversations/` con los enlaces o exports de las
  conversaciones con LLMs (requisito explícito del desafío).

# CONVENCIONES
- Código, nombres, commits y documentación técnica en **inglés**.
- Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`) con commits pequeños
  y progresivos que muestren la evolución del trabajo (no un único commit gigante).
- Sin código muerto, sin over-engineering: si un patrón no aporta, no se usa.

# FORMA DE TRABAJO
1. Primero propón la estructura de carpetas y el modelo de dominio, y espera
   mi confirmación.
2. Implementa en este orden: dominio + tests unitarios → casos de uso → API →
   MySQL → frontend → E2E → CI → README.
3. Después de cada etapa, ejecuta los tests y muestra los resultados antes de continuar.
4. Si algo del enunciado es ambiguo, explicita el supuesto en el README en
   lugar de inventar requisitos.

# CRITERIOS DE ACEPTACIÓN
- `docker compose up` levanta todo y la app funciona en el navegador.
- Todos los tests pasan en CI y la cobertura del dominio es ≥ 95%.
- Un revisor entiende la solución leyendo solo `domain/portfolio.py` y el README.
- Las conversaciones con LLMs están incluidas en el repositorio.
```

---

Tres recomendaciones para la entrega:
- **Guarda esta conversación y las siguientes.** El desafío exige compartirlas; puedes exportarlas o enlazarlas en `docs/llm-conversations/`.
- **Revisa y entiende cada línea.** En la entrevista probablemente te pidan explicar o modificar `rebalance()` en vivo.
- **Si te falta tiempo, prioriza el dominio y sus tests.** Lo que más pesa es la clase `Portfolio`, sus tests y un buen README; el frontend y MySQL son un extra.

I'm working out how to frame a professional prompt for this project, leaning toward Spanish since the user writes in it. I'm also considering whether to mention sharing the LLM conversations, and I want to keep the prompt focused because Fintual values simplicity and overengineering a simple task could hurt.

I'm deciding to write the prompt in Spanish, since the user writes in Spanish, while noting that any code would stay in English.

---

## User

Necesito que también contemple qué sucede si hay valores negativos de acuerdo con la lógica planteada, y qué sucede con el precio 0 o el estado inicial del portafolio.

---

## Assistant (Cursor agent)

Estas son las reglas que propongo para valores negativos, ceros y portafolio inicial, seguidas del bloque para agregar al prompt.

## Resumen de la lógica

La idea base es simple. `rebalance()` calcula `diff = target_value - current_value` para cada acción, y **el signo de `diff` decide la orden**:

| Resultado de `diff` | Significado | Orden |
|---|---|---|
| `diff > 0` | Hay menos de lo que debería | **BUY** |
| `diff < 0` | Hay más de lo que debería | **SELL** |
| `diff == 0`, o menor que el umbral | Ya está balanceado | Ninguna orden |

Un **negativo en el resultado es normal**: indica una venta. En cambio, un **negativo en los datos de entrada es inválido** y debe rechazarse.

**Valores negativos en la entrada:**
- **Precio negativo:** error. Un precio no puede ser negativo.
- **Porcentaje de asignación negativo:** error. Equivaldría a una posición corta (*short*), algo que no corresponde en una app de inversión personal.
- **Cantidad negativa de acciones:** error, por la misma razón: no se soportan posiciones cortas.
- **Venta mayor a lo que tienes:** no puede ocurrir. Como el objetivo nunca es menor que 0, lo máximo que se vende es el 100% de esa posición. Igual conviene dejarlo cubierto con un test.

**Valores en cero:**
- **Precio 0:** error. Las unidades se calculan como `monto / precio`, así que habría una división por cero. Además, un precio 0 suele significar que no hay dato de precio.
- **Asignación de 0% para una acción:** válido. Se vende toda esa posición, igual que con una acción que no aparece en la asignación.
- **Posición con cantidad 0:** válido. Se trata como si no la tuvieras y, si está en la asignación, se compra.
- **Portafolio ya balanceado:** devuelve una lista vacía, sin órdenes.

**Portafolio inicial (valor total 0):**
- **Sin acciones y sin efectivo:** no hay capital para distribuir. Devuelve una lista vacía, sin error y sin dividir por cero.
- **Inversión inicial o depósito nuevo:** se agrega un parámetro opcional `rebalance(cash_to_invest=0)`. La base pasa a ser `total_value + cash_to_invest`, y todo se compra según la asignación. Este parámetro va más allá del enunciado; se agrega para resolver el caso inicial y debe quedar documentado como supuesto.
- **Asignación vacía o que no suma 100%:** error, siempre.

---

## Bloque para agregar al prompt

Pégalo justo después de la sección `# REGLAS DE DOMINIO`:

```markdown
# CASOS BORDE: NEGATIVOS, CERO Y ESTADO INICIAL (obligatorio)
Principio: un valor negativo en el RESULTADO es válido (diff < 0 significa SELL).
Un valor negativo en la ENTRADA es inválido y se rechaza con excepciones de
dominio específicas: InvalidPriceError, InvalidAllocationError,
InvalidQuantityError.

Reglas:
1. Signo del diff (target_value - current_value):
   - diff > 0 → BUY
   - diff < 0 → SELL
   - |diff| == 0 o menor que el umbral → sin orden
2. Precio < 0 o precio == 0 → InvalidPriceError
   (un precio 0 rompe el cálculo de unidades por división por cero).
3. Porcentaje de asignación < 0 → InvalidAllocationError (no hay short selling).
4. Porcentaje de asignación == 0 → válido: se vende el 100% de esa posición.
5. Asignación vacía o que no suma 100% (tolerancia 0.0001) → InvalidAllocationError.
6. Cantidad < 0 → InvalidQuantityError (no se soportan posiciones cortas).
7. Cantidad == 0 → válido: se trata como no poseída y se compra si está asignada.
8. Una orden SELL nunca puede superar la cantidad poseída (invariante + test).
9. Ningún cálculo puede dividir por cero.
10. Estado inicial:
    - total_value == 0 y cash_to_invest == 0 → devuelve [] (sin error).
    - Portafolio vacío con cash_to_invest > 0 → solo órdenes BUY según la
      asignación, cuyo monto total sea igual a cash_to_invest.
    - Firma: rebalance(cash_to_invest: Decimal = Decimal("0")); cash_to_invest < 0
      → error. Documentar en el README que es una extensión del enunciado.
11. Portafolio ya balanceado → [].

Validaciones en todas las capas:
- Dominio: excepciones (es la fuente de verdad).
- API: Pydantic con gt=0 / ge=0 y respuesta 422 con un mensaje claro.
  Mapear las excepciones de dominio a 400/422.
- MySQL: CHECK constraints (price > 0, quantity >= 0, percentage BETWEEN 0 AND 100).
- Frontend: validación del formulario con mensajes en español y botón
  deshabilitado si la asignación no suma 100%.

Tests requeridos (parametrizados):
- Precio negativo, precio 0, porcentaje negativo, cantidad negativa → error.
- Porcentaje 0 → venta total.
- Cantidad 0 + acción asignada → compra.
- Portafolio vacío sin efectivo → [].
- Portafolio vacío + cash_to_invest=1000 con 40/60 → BUY 400 / BUY 600.
- Portafolio balanceado → [].
- Ninguna venta supera lo poseído.
- Neutralidad de caja: compras − ventas == cash_to_invest.
- API: payload con valores negativos → 422.
- E2E: el formulario no permite enviar valores negativos ni sumas distintas de 100%.

Documentar en el README una tabla de "Casos borde y decisiones" con esta lógica.
```

---

**Ejemplo numérico para el README.** Supongamos META a $100 y AAPL a $200, con asignación 40% META / 60% AAPL:

| Escenario | Holdings | Resultado |
|---|---|---|
| Normal | 6 META ($600), 2 AAPL ($400). Total: $1.000 | SELL 2 META ($200), BUY 1 AAPL ($200) |
| Inicial vacío | Nada | `[]` |
| Inicial con `cash_to_invest=1000` | Nada | BUY 4 META ($400), BUY 3 AAPL ($600) |
| Precio de META = 0 | — | `InvalidPriceError` |
| META con 0% asignado (AAPL al 100%) | 6 META, 2 AAPL | SELL 6 META, BUY 3 AAPL |

I'm working out how the prompt should handle negative values: negative prices, negative allocation percentages, and negative quantities for short positions. A price of zero also has to count as invalid, since it would make the unit calculation impossible.

Now I'm working through the zero and empty-portfolio cases: a zero price is invalid because it breaks the unit calculation, and a zero allocation means selling the whole position. For a portfolio with no capital, I'm weighing whether rebalance should return an empty list or accept an optional cash parameter for the initial investment.

---

## User

¿Qué ocurre si el precio de la acción llega a ser negativo o 0, o cuando una persona recién comienza como cliente sin posiciones? Ajusta el prompt para cubrir esos casos.

---

## Assistant (Cursor agent)

Este es el prompt completo, ya con los tres escenarios de negocio que pediste:
- **El precio de una acción cae a 0**, por ejemplo por quiebra, suspensión o salida de bolsa.
- **Llega un precio negativo**, que en acciones es imposible y debe tratarse como error de datos.
- **Un cliente nuevo** empieza desde cero.

Reemplaza el prompt anterior por este:

```markdown
# ROL
Actúa como un Senior Software Engineer / Tech Lead con experiencia en fintech,
arquitectura limpia, principios SOLID, patrones de diseño y testing. Escribes
código de producción claro, simple y bien documentado (KISS, YAGNI).

# CONTEXTO
Estoy postulando a Fintual. Debo entregar un repositorio público en GitHub que
resuelva este desafío (enunciado original):

> You're building a portfolio management module, part of a personal investments
> and trading app.
> - Construct a simple Portfolio class that has a collection of Stocks. Assume
>   each Stock has a "Current Price" method that receives the last available price.
> - The Portfolio class has a collection of "allocated" Stocks that represents
>   the distribution of the Stocks the Portfolio is aiming (i.e. 40% META, 60% AAPL).
> - Provide a portfolio rebalance method to know which Stocks should be sold and
>   which ones should be bought to have a balanced Portfolio based on the
>   portfolio's allocation.
> - Add documentation/comments to understand your thinking process and solution.
> - If you use LLMs that's ok, but you must share the conversations.

# OBJETIVO
Monorepo con:
1. Núcleo de dominio puro en Python (sin frameworks): es la respuesta principal.
2. API REST con FastAPI.
3. Persistencia en MySQL detrás de un Repository.
4. Frontend en Vue 3 (Composition API + Pinia).

# MODELO DE DOMINIO
- `Stock`: `symbol` y `current_price() -> Decimal | None`, obtenido desde un
  `PriceProvider` inyectado (interfaz).
- `Holding`: acción + cantidad (`Decimal`, se permiten fracciones).
- `Allocation`: mapa `symbol -> Percentage`. Debe sumar 100%.
- `Portfolio`: holdings, allocation y `cash` (efectivo disponible, >= 0).
  - `total_value()` = cash + Σ(quantity × price) de las acciones con precio válido.
  - `deposit(amount)`: amount > 0.
  - `rebalance(cash_to_invest: Decimal = 0) -> RebalancePlan`.
- `RebalancePlan`: `orders: list[RebalanceOrder]`, `warnings: list[RebalanceWarning]`,
  `unallocated_cash: Decimal`.
- `RebalanceOrder`: symbol, side (BUY | SELL), quantity, amount, price.
- Usar `Decimal` (nunca `float`) para dinero, con redondeo documentado.

# LÓGICA CENTRAL DEL REBALANCEO
Para cada acción operable:
  base         = total_value + cash_to_invest
  target_value = base × target_pct
  diff         = target_value − current_value
  diff > 0 → BUY
  diff < 0 → SELL
  |diff| < threshold → sin orden
Un diff negativo es normal: significa vender.
Un valor negativo en los DATOS DE ENTRADA es inválido.

# ESCENARIOS DE NEGOCIO (obligatorios, testeados y documentados)

## 1. El precio de una acción baja, pero sigue siendo > 0
- Es un caso normal. Su peso real cae bajo el objetivo, así que el plan
  COMPRA más de esa acción vendiendo las que quedaron sobreponderadas
  (rebalanceo disciplinado: "comprar barato, vender caro").
- Test: META cae 50% → el plan compra META y vende AAPL.

## 2. El precio de una acción llega a 0 (quiebra, suspensión, delisting)
- Su valor de mercado es 0: no aporta al total_value.
- No se genera SELL, porque vender a 0 no recupera dinero, ni BUY, porque no
  se puede operar. La acción se marca como NO OPERABLE.
- Se agrega un warning `STOCK_PRICE_ZERO` con el symbol al plan.
- Su porcentaje objetivo se REDISTRIBUYE proporcionalmente entre las acciones
  operables (Strategy: `ProportionalRedistributionPolicy`). Ejemplo: 40% META
  (precio 0), 30% AAPL, 30% MSFT → AAPL 50%, MSFT 50%.
- Política alternativa intercambiable: `KeepAsCashPolicy` (ese % queda en
  efectivo). Documentar el trade-off en el README.
- Si TODAS las acciones asignadas tienen precio 0 → plan sin órdenes, warning
  `NO_TRADEABLE_STOCKS` y todo el efectivo queda como unallocated_cash.
- El cálculo nunca debe dividir por cero.

## 3. Se recibe un precio negativo
- En acciones es imposible (responsabilidad limitada: lo máximo que puede
  perder una acción es el 100% de su valor). Se trata como ERROR DE DATOS del
  proveedor de precios.
- El dominio lanza `InvalidPriceError`. NO se rebalancea con datos corruptos,
  porque operar con un precio erróneo puede causar pérdidas reales al cliente.
- La API responde 422 con un mensaje claro y se registra un log de error.

## 4. Precio no disponible (None, proveedor caído)
- Se lanza `PriceUnavailableError` y no se genera un plan parcial: es más
  seguro no operar que operar a medias. Documentar esta decisión.

## 5. Cliente nuevo (onboarding)
Estados del ciclo de vida, que deben ser explícitos y testeados:
  a) Cliente sin asignación definida → `rebalance()` lanza
     `AllocationNotDefinedError` ("Define tu perfil de inversión").
  b) Con asignación, pero sin dinero (total_value == 0 y cash_to_invest == 0)
     → plan vacío, sin error, con warning `NO_FUNDS` ("Haz tu primer depósito").
  c) Primer depósito (`deposit(1000)` o `cash_to_invest=1000`) → solo órdenes
     BUY según la asignación. Ejemplo: 40/60 → BUY $400 META, BUY $600 AAPL.
  d) Depósitos posteriores → el nuevo dinero se usa para corregir
     desbalances, priorizando compras para minimizar ventas.
- Depósito <= 0 → `InvalidAmountError`.

## 6. Otras validaciones de entrada
- Porcentaje < 0 → `InvalidAllocationError` (no hay short selling).
- Porcentaje == 0 → válido: se vende el 100% de esa posición.
- La asignación no suma 100% (tolerancia 0.0001) → `InvalidAllocationError`.
- Cantidad < 0 → `InvalidQuantityError`.
- Cantidad == 0 → válido: se trata como no poseída.
- Acción en cartera pero fuera de la asignación → se vende completa.
- Una venta nunca supera la cantidad poseída (invariante).
- Portafolio ya balanceado → plan sin órdenes.
- Neutralidad de caja: Σ compras − Σ ventas == cash_to_invest − unallocated_cash.

# ARQUITECTURA Y PATRONES (hexagonal)
backend/app/{domain, application, infrastructure, api} + tests/{unit, integration, e2e}
frontend/src/{components, views, stores, composables, services, types} + tests/{unit, e2e}

Patrones y principios:
- SOLID, aplicado y explicado brevemente en el README.
- Strategy: `RebalanceStrategy` y `ZeroPricePolicy`.
- Repository + Unit of Work: `PortfolioRepository` / `MySQLPortfolioRepository`.
- Dependency Injection vía `Depends` de FastAPI.
- DTOs (Pydantic v2) separados de las entidades.
- Value Objects inmutables: `Money`, `Percentage`, `Symbol`.
- Excepciones de dominio propias, mapeadas a códigos HTTP en un solo lugar.
- `InMemoryPriceProvider` para tests y demo.

# STACK Y CALIDAD
- Backend: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic,
  MySQL 8 (InnoDB, DECIMAL(18,6), CHECK price >= 0, quantity >= 0,
  percentage BETWEEN 0 AND 100, cash >= 0), pytest, pytest-cov
  (dominio ≥ 95%), Ruff, mypy (strict).
- Frontend: Vue 3 + Vite + TypeScript, `<script setup>`, Pinia, Vue Router,
  ESLint + Prettier, Vitest + Vue Test Utils, Playwright.
  - Pantallas: onboarding (definir asignación + primer depósito), portafolio
    (holdings, pesos actual vs. objetivo) y plan de rebalanceo (BUY verde,
    SELL rojo, warnings en amarillo).
  - Validación de formularios: sin negativos, suma igual a 100%, depósito > 0.
  - Estados de carga, error y vacío ("Aún no tienes inversiones").
- DevOps: docker-compose (mysql, backend, frontend), GitHub Actions (lint,
  typecheck, tests), `.env.example`, Makefile y pre-commit.

# TESTING (parametrizado)
- Unit (dominio): los 6 escenarios anteriores, cada uno con al menos un test.
  - Precio baja → compra más.
  - Precio 0 → warning + redistribución (probar ambas políticas).
  - Todas las acciones en 0 → plan vacío.
  - Precio negativo → error.
  - Precio None → error.
  - Cliente sin asignación / sin fondos / primer depósito.
  - Validaciones de entrada.
  - Neutralidad de caja.
- Integration: repositorio contra MySQL (base de test aislada) y endpoints
  con TestClient (422 ante valores negativos).
- Frontend unit: componentes, composables y store de Pinia con API mockeada.
- E2E: cliente nuevo → define 40/60 → deposita 1000 → ve BUY 400 / BUY 600 →
  cambia el precio de META → ve el nuevo plan.

# DOCUMENTACIÓN
- README con:
  - Problema y solución.
  - Cómo correrlo y testearlo.
  - Diagrama de arquitectura (Mermaid).
  - Proceso de pensamiento y supuestos.
  - Tabla "Escenarios y decisiones": precio baja / 0 / negativo / None y
    cliente nuevo, con su porqué.
  - Ejemplos numéricos paso a paso.
  - Mejoras futuras: comisiones, impuestos, lotes mínimos, precios en tiempo
    real y horario de mercado.
- Docstrings que expliquen el POR QUÉ de cada decisión.
- OpenAPI con ejemplos.
- `docs/llm-conversations/` con las conversaciones con LLMs (requisito del desafío).

# CONVENCIONES
- Código, commits y documentación técnica en inglés. Textos de la UI en español.
- Conventional Commits pequeños y progresivos.
- Sin over-engineering: cada patrón debe justificar su existencia.

# FORMA DE TRABAJO
1. Propón la estructura y el modelo de dominio, y espera mi confirmación.
2. Orden: dominio + tests → casos de uso → API → MySQL → frontend → E2E → CI → README.
3. Ejecuta los tests después de cada etapa y muestra los resultados.
4. Si algo es ambiguo, explicita el supuesto en el README.

# CRITERIOS DE ACEPTACIÓN
- `docker compose up` levanta todo y la app funciona.
- CI en verde y cobertura del dominio ≥ 95%.
- Los escenarios de precio 0, precio negativo y cliente nuevo están cubiertos
  por tests y explicados en el README.
- Las conversaciones con LLMs están incluidas en el repositorio.
```

Por qué propongo estas decisiones:
- **Precio negativo:** se bloquea la operación. Una acción no puede valer menos de 0, así que ese dato solo puede venir de un error del proveedor, y operar con datos corruptos puede causar pérdidas reales al cliente.
- **Precio en 0:** no se genera ninguna orden para esa acción y se emite una advertencia. Su porcentaje objetivo se reparte entre las demás acciones. Si prefieres dejarlo en efectivo, la política es intercambiable gracias al patrón Strategy.
- **Cliente nuevo:** hay tres estados distintos. Sin perfil de inversión es un error; con perfil pero sin dinero, el plan sale vacío con un aviso; con el primer depósito, el plan solo tiene compras.

I'm working out how to revise the prompt to cover business cases like a stock price falling to zero or going negative, and a new client making their first deposit, then returning the full integrated version.

I'm settling how a stock at zero should be handled: it can't be sold for anything and can't be bought, so I'm leaning toward valuing it at zero, flagging it as untradeable, and spreading its target allocation across the tradeable stocks. A missing price or a negative one would get different treatment, since those point to bad data rather than a real collapse.

I'm settling how the rebalance result should be shaped: a `RebalancePlan` carrying the orders along with any warnings. For a new client, I'm thinking the flow is to pick a risk profile and allocation, then the first deposit is all buys, with a minimum deposit above zero and fractional shares allowed. If there's no deposit there's nothing to do, so the plan comes back empty, and if no allocation exists yet I'd return an `AllocationNotDefined` error instead.

---

## User

¿Qué otras preguntas o casos borde se te ocurrirían a ti?

---

## Assistant (Cursor agent)

Se me ocurren varias que hoy **no están en el prompt** y que en una entrevista te van a preguntar fijo. Si no dejas el supuesto explícito en el README, parece que no las pensaste.

Te las ordeno por importancia:

### 1. Las críticas: cambian todo el cálculo

**1. ¿Acciones fraccionarias o solo enteras?**
Si tu portafolio vale $100 y META cuesta $600, el 40% objetivo son $40: no puedes comprar ni 1 acción. Hay que decidir: ¿se permiten fracciones (como hace Fintual en la práctica) o se redondea a enteros y queda caja residual? Es la pregunta más importante de todas.

**2. ¿Hay comisiones, spread o impuestos?**
Si vender cuesta comisión, rebalancear por $1 de diferencia es perder plata. De ahí sale el monto mínimo por orden. Supuesto recomendado: "sin comisiones en esta versión, pero con umbral mínimo de orden de $1".

**3. ¿El rebalanceo ejecuta las órdenes o solo las recomienda?**
El enunciado dice *"know which should be sold and bought"*: sugiere que **genera un plan, no ejecuta trades reales**. Hay que decirlo explícitamente, porque si ejecutara, necesitarías integración con un bróker.

**4. ¿La caja (cash) es parte del portafolio?**
¿El 100% debe estar siempre invertido en acciones, o puede quedar efectivo sin invertir? Esto define si `total_value` incluye cash o no.

**5. ¿Se priorizan las compras con dinero nuevo antes que vender?**
En la práctica (y por impuestos/comisiones) es mejor corregir desbalances con depósitos nuevos que vender. ¿Tu `rebalance()` usa primero el `cash_to_invest` disponible?

### 2. Robustez y datos sucios

**6. ¿Qué pasa con el redondeo de centavos?**
Al multiplicar porcentajes con `Decimal` quedan residuos de $0.01. ¿Quién se queda con ese centavo? Hay que definir una regla (ej: va a la posición más grande) o los tests van a fallar por un centavo.

**7. ¿Qué pasa si el precio está desactualizado?**
El método `current_price` recibe "el último precio disponible". Si el mercado está cerrado o el precio es de ayer, ¿rebalanceas igual? Supuesto serio: el precio viene con timestamp y si es muy viejo se lanza `PriceUnavailableError`.

**8. ¿Qué pasa con un stock split?**
Si META hace un split 2x1, el precio cae 50% pero nadie perdió plata: tienes el doble de acciones. Un sistema ingenuo creería que perdió 50% y compraría desesperado. Pregunta excelente para lucirse en el README como "fuera de alcance, pero identificado".

**9. ¿Acciones en monedas distintas?**
¿Todas en USD, o una puede estar en CLP/EUR? Si hay monedas distintas, necesitas tipo de cambio, y eso complica `total_value`.

**10. Datos sucios de entrada**
Símbolos duplicados (`AAPL` dos veces en la asignación), símbolos en minúscula (`aapl`), símbolo que no existe. El dominio debería normalizar a mayúsculas y rechazar duplicados.

**11. ¿El rebalanceo converge?**
Test de idempotencia: si aplicas el plan y vuelves a llamar `rebalance()` con los mismos precios, el resultado debe ser **vacío**. Si no converge, tu algoritmo está mal.

### 3. Lógica de negocio (visión Fintual)

**12. ¿Por qué se rebalancea? ¿Por monto o por porcentaje de drift?**
No es lo mismo "rebalancea si la diferencia es > $1" que "rebalancea si el peso se desvió más de 5 puntos del objetivo". El segundo es más típico en robo-advisors.

**13. ¿Las órdenes se explican solas?**
Un buen producto le dice al usuario *por qué*: "Vende 2 META porque está en 60% y tu objetivo es 40%". Cada orden debería incluir peso actual vs. objetivo. Esto es exactamente el tipo de detalle que Fintual valora.

**14. ¿Qué pasa si el usuario cambia su asignación?**
Pasa de 40/60 a 50/50. El plan resultante debería recalcularse desde cero, no desde el plan anterior.

### 4. Las que te harán en la entrevista en vivo

- *"¿Cómo extenderías esto a bonos o fondos mutuos sin reescribir `Portfolio`?"* → ahí brilla el patrón Strategy / la abstracción `Asset` en vez de `Stock`.
- *"¿Cómo obtendrías precios reales sin acoplar el dominio?"* → `PriceProvider` con un adaptador a Yahoo Finance, por ejemplo.
- *"¿Qué complejidad tiene tu rebalanceo?"* → O(n), una pasada por activo.
- *"¿Qué pasa si el precio cambia entre que calculas y ejecutas?"* → slippage; el plan es una recomendación al momento de calcularlo.
- *"¿Cómo harías esto para 100.000 portafolios?"* → performance, cache de precios, batch.

---

### Bloque listo para pegar en tu prompt

```markdown
# OPEN QUESTIONS & ASSUMPTIONS (document in README)
Before coding, resolve and explicitly document:
1. Fractional shares are allowed (Decimal quantities). If whole shares only,
   define lot-size rounding and residual cash handling.
2. No commissions/taxes in this version, but a minimum order threshold
   prevents pointless trades.
3. rebalance() only produces a recommended plan; it does NOT execute trades.
4. Cash is part of the portfolio: total_value includes available cash.
5. New deposits are used before selling (buy-first correction strategy).
6. Cent rounding residual goes to the largest position; document the rule.
7. Prices carry a timestamp; stale prices raise PriceUnavailableError.
8. Stock splits/corporate actions are out of scope but acknowledged.
9. All symbols are normalized to uppercase; duplicates are rejected.
10. Idempotency property: applying the plan and rebalancing again with the
    same prices must return an empty plan (property-based test).
11. Each order includes current weight vs. target weight (explainability).
12. Complexity: O(n) over the number of assets; document it.

Each assumption must appear in the README with a one-line justification.
```

Si quieres, te recompilo el prompt final completo con todo integrado: dominio, negativos, precio 0, cliente nuevo **y** estas 14 preguntas.

---

## User

De acuerdo, respóndelas y agrégalas al prompt.

Incluye los casos más completos: acciones enteras, fraccionarias, etc., respondiendo cada pregunta.

---

## Assistant (Cursor agent)

Perfecto: no te dejo las preguntas abiertas, te las **resuelvo con una decisión concreta para el prompt**. La más compleja es la 1, así que parto por ahí.

---

## 1. Acciones enteras vs. fraccionarias (la decisión crítica)

Esta decisión cambia el algoritmo completo, los tipos de datos y los tests:

| Aspecto | Fraccionarias | Solo enteras |
|---|---|---|
| Cantidad | `Decimal` con hasta 8 decimales | `int` |
| Qué manda | El **monto** en dinero: objetivo exacto | La **cantidad** de acciones: monto aproximado |
| ¿Llega al 40%/60% exacto? | Sí, exacto | No: queda dentro de ±1 acción del objetivo |
| Portafolio chico ($1.000) | Funciona: puedes comprar $400 de una acción de $350 | Falla: no puedes comprar ni 1 acción si cuesta $600 y tu objetivo es $400 |
| Cash residual | Cero (salvo umbral o precio cero) | Siempre queda caja sin invertir menor al precio de 1 acción |
| Realismo | Apps fintech modernas desde montos pequeños | Mercados tradicionales, acciones indivisibles |
| Tests | Simples | Hay que testear redondeo a la baja, lotes, residuos |

**Ejemplo donde divergen.** Depósito inicial de $1.000, asignación 40% META / 60% AAPL, META cuesta $350 y AAPL $200:

- **Fraccionarias:** BUY 1,14285714 META ($400 exactos) + BUY 3 AAPL ($600). Cash final: $0. Pesos finales: 40%/60% perfectos.
- **Enteras:** META objetivo $400 → `floor(400/350) = 1` acción ($350). AAPL: 3 acciones ($600). Total comprado: $950. **Quedan $50 de caja sin invertir** y los pesos reales son 35% / 60% / 5% caja. Es imposible hacerlo mejor con enteros.

Y hay un segundo problema con enteras vender: si tienes 3 META a $350 (=$1.050) y tu objetivo es $600, `floor(600/350)=1`, así que vendes **2 acciones ($700)**, no los $450 de diferencia teórica. Te pasas de largo hacia abajo. Con enteras nunca calza perfecto.

**Mi decisión para tu prompt (híbrida, es la que mejor puntúa):**

- El dominio guarda cantidades como `Decimal` (soporta ambas).
- El `Portfolio` tiene un campo `share_mode: FRACTIONAL | WHOLE`, **default `FRACTIONAL`**.
- Se implementan **dos estrategias intercambiables** que comparten el cálculo de objetivos y solo difieren en la conversión monto→cantidad:
  - `FractionalShareStrategy`: `cantidad = monto / precio`, monto manda, cantidad a 8 decimales.
  - `WholeShareStrategy`: `cantidad_objetivo = floor(monto_objetivo / precio)`, cantidad manda, monto = cantidad × precio. Si el objetivo no alcanza para 1 acción → 0 órdenes + warning `BELOW_ONE_SHARE`.
- Frontend: selector al crear el portafolio, default fraccionario, y muestra la caja residual en modo entero.

Justificación: el enunciado solo habla de porcentajes, sin mencionar lotes, así que lo fraccionario es la lectura natural y simple. Lo entero queda implementado como estrategia alternativa y testeada: demuestras que entiendes el problema real sin complicar el camino principal. Si te falta tiempo, `FRACTIONAL` es obligatorio y `WHOLE` puede bajar a "documentado + 4 tests".

Precio con muchos decimales (ej: $0,123456): el precio se guarda con 8 decimales, pero los **montos de las órdenes** se redondean a los decimales de la moneda (2 en USD/EUR en esta versión). En modo fraccionario el monto manda: la cantidad mostrada puede no multiplicar exacto por centavos de diferencia, y eso se documenta.

---

## Respuestas a las demás preguntas

**2. Comisiones, spread e impuestos → Fuera de alcance en v1, pero con protección.**
`fee_rate = 0` fijo. La invariante de caja queda limpia y testeable. La protección real contra comisiones futuras es el monto mínimo por orden (pregunta 12). El README lo declara como limitación y mejora futura, con la fórmula de dónde entraría el fee.

**3. ¿Ejecuta o recomienda? → Solo recomienda.**
`rebalance()` devuelve un `RebalancePlan` inmutable con `calculated_at`. No toca bróker, no muta el portafolio, no persiste nada. La API es un `POST /rebalances/calculate` sin efectos secundarios: misma entrada = misma salida (determinismo testeable). La ejecución real sería una capa externa futura.

**4. ¿El cash es parte del portafolio? → Sí, y su objetivo es 0%.**
`total_value = cash + Σ(quantity × price)`. La asignación suma 100% en acciones, o sea la caja objetivo es 0% implícito. Puede quedar caja residual por umbral, precio cero o modo entero: eso se reporta como `unallocated_cash`, no se esconde.

**5. ¿Priorizar compras con dinero nuevo antes de vender? → Sí, con dos modos.**
- `FULL` (default): rebalanceo completo al objetivo; el dinero nuevo entra a la base (`cash + holdings + cash_to_invest`) y si alcanza para corregir el desbalance, el propio cálculo no genera ventas.
- `INVEST_ONLY`: solo BUYs con la caja disponible, sin vender nada. Si la caja no alcanza para todos los underweights, las compras se escalan proporcionalmente. No llega al objetivo: es corrección parcial "sin vender".
Ambos comparten cálculo de objetivos; difieren solo en filtrar/escalar órdenes.

**6. Redondeo de centavos → Regla determinista.**
Cada monto se cuantiza a 2 decimales con `ROUND_HALF_UP`. La suma de órdenes puede diferir en 1-2 centavos de la suma teórica: el residual se ajusta en la orden de mayor monto (nunca dejándola ≤ 0; si pasa, sigue a la siguiente) y la cantidad fraccionaria se recalcula desde el monto ajustado. Invariante testeada: `compras − ventas = cash_to_invest − (cash_after − cash_before)` **al centavo exacto**. En modo entero no hay ajuste: la cantidad manda y el residual queda en caja.

**7. Precio viejo / mercado cerrado → Se bloquea con precio vencido.**
El precio no es un `Decimal` suelto: es un `PriceSnapshot(symbol, price, currency, observed_at)`. `Stock.current_price(snapshot)` lo valida (símbolo y moneda coincidentes). La capa de aplicación exige `now − observed_at ≤ TTL` (default 15 min para acciones, configurable; el dominio no sabe de horarios de mercado, eso es del proveedor). Si vence → `StalePriceError`, sin plan. Se inyecta un `Clock` para que los tests controlen el tiempo sin esperas. En el demo, el proveedor en memoria estampa con la hora actual al arrancar.

**8. Stock splits → Fuera de alcance, pero con invariante explícita.**
El dominio asume que **holdings y precios están en el mismo estado post-split**. Ajustar cantidades ante un split es trabajo de un módulo de acciones corporativas en infraestructura (escucha el evento, ajusta holdings), nunca del cálculo de rebalanceo. Queda documentado como limitación conocida en el README.

**9. Monedas distintas → Una moneda por portafolio en v1.**
Todo `Money`, precio y orden lleva `currency` (ISO 4217). Mezclar monedas → `MixedCurrencyError`. La conversión de moneda, si existe, la hace el proveedor de precios en infraestructura antes de entregar el snapshot; el dominio jamás convierte. En esta versión solo monedas de 2 decimales (USD, EUR, GBP) por simplicidad de redondeo, documentado.

**10. Datos sucios → Normalizar y rechazar duplicados.**
`Symbol` = VO inmutable: trim + mayúsculas, regex `^[A-Z0-9.\-]{1,12}$` (acepta `BRK.B`). Duplicados en la **asignación** → error (porcentajes ambiguos). Duplicados en **holdings** → se suman en una sola posición (invariante: una posición por símbolo). Un símbolo sintácticamente válido pero inexistente no lo juzga el dominio: el proveedor no tendrá precio → `PriceUnavailableError`.

**11. Idempotencia / convergencia → Propiedad testeada.**
Aplicar el plan sobre el portafolio y volver a rebalancear con los mismos precios → **lista de órdenes vacía**. En fraccionario es exacta; en entero es exacta por la lógica `floor`; con precio cero, las órdenes también vacían (los warnings sí se repiten, y eso está bien). Se agrega test de propiedad (Hypothesis o casos parametrizados con generación aleatoria): convergencia + ninguna venta supera lo poseído + invariante de caja, para portafolios válidos generados al azar.

**12. ¿Monto mínimo o % de drift? → Ambos, con default conservador.**
- `min_trade_amount = $1.00` (configurable): diferencia menor → sin orden, queda en caja y se reporta en `skipped` con motivo `BELOW_MIN_TRADE`.
- `drift_tolerance_pct` default **0** (el enunciado pide llegar a la asignación, así que el default es exacto); configurable para quien quiera tolerancia tipo "solo si se desvió >1%".
- Excepción: salir de una posición (objetivo 0%) **siempre** genera venta, aunque sea $0,50, para no dejar polvo eterno en la cartera.
- Borde: diferencia **igual** al mínimo sí genera orden (`>=`).

**13. Explicabilidad → Cada orden lleva su porqué.**
`RebalanceOrder(symbol, side, quantity, amount, price, current_weight_pct, target_weight_pct, reason)` con `reason ∈ {NEW_POSITION, UNDERWEIGHT, OVERWEIGHT, EXIT_POSITION}`. El plan incluye además `cash_before`, `cash_to_invest`, `unallocated_cash`, `calculated_at`, `mode`, `share_mode`, `currency`, `warnings[]` y `skipped[]`. La UI muestra peso actual vs. objetivo por fila: eso es producto Fintual, no solo código.

**14. Si el usuario cambia su asignación → Se reemplaza atómica y se recalcula desde cero.**
`set_allocation()` valida (suma 100%, sin negativos, sin duplicados) e incrementa `allocation_version`. El rebalanceo es cálculo puro y stateless: siempre holdings actuales contra asignación actual. Nada de planes incrementales. Si la nueva asignación excluye una acción que tienes → se vende completa (`EXIT_POSITION`).

**Extra entrevista — extender a bonos/fondos:** se crea un `Asset` Protocol mínimo (`symbol`, `currency`, `asset_class`) y `Stock` es su primera implementación; el `PriceProvider` batch (`get_snapshots(assets) -> dict[Symbol, PriceSnapshot]`) despacha por clase en infraestructura. Agregar un fondo mañana = nueva clase + adaptador, cero cambios en `Portfolio.rebalance()`. **Precios reales:** adaptador en infraestructura (Yahoo/broker) con batch, timeout, retry y cache; el dominio solo ve snapshots. **Escala:** cálculo O(n+m) con dict por símbolo, una sola pasada, precios en batch (nada de N+1); el endpoint es stateless por request. **Slippage:** el plan vence (`expires_at = calculated_at + TTL`); una capa de ejecución futura debe re-fetchear precio y descartar el plan si se desvió >1%: el plan es una recomendación al instantetas calculado, no una garantía.

---

## Bloque para agregar al prompt (reemplaza el de "OPEN QUESTIONS")

```markdown
# DECISIONS RESOLVED (mandatory, do not reopen)
These decisions are part of the spec. Implement exactly this.

## Share mode (most important decision)
- Holding.quantity is Decimal (up to 8dp). Portfolio.share_mode: FRACTIONAL (default) | WHOLE.
- Two interchangeable strategies share target calculation, differ in conversion:
  - FractionalShareStrategy: amount is authoritative. qty = diff_amount / price (8dp HALF_UP).
  - WholeShareStrategy: quantity is authoritative. target_qty = floor(target_amount / price),
    delta_qty = target_qty - current_qty; if target < 1 share -> 0 orders +
    warning BELOW_ONE_SHARE. Residual stays as cash.
- Whole mode: quantities must be integer-valued (validated in domain).
- Prices stored at 8dp; order amounts quantized to currency exponent (2dp in v1).
- Required examples in tests:
  - $1000 cash, META $350 / AAPL $200, 40/60:
    FRACTIONAL -> BUY 1.14285714 META ($400), BUY 3 AAPL ($600), cash_after 0.
    WHOLE -> BUY 1 META ($350), BUY 3 AAPL ($600), cash_after $50.
  - Overweight whole sell overshoots (3 META @350, target $600 -> sell 2). Document it.

## Cash, modes and execution
- total_value = cash + holdings value. Target cash = 0% (allocation sums 100% in stocks).
- rebalance() only CALCULATES a plan. It never executes, mutates or persists.
  API: POST /rebalances/calculate, deterministic, no side effects.
- mode=FULL (default): full target rebalancing; base = cash + holdings + cash_to_invest.
- mode=INVEST_ONLY: buys only, capped at available cash, scaled proportionally
  if cash is insufficient; never sells.
- Plan carries cash_before, cash_to_invest, unallocated_cash (cash_after),
  calculated_at, expires_at (= calculated_at + price TTL), mode, share_mode, currency.

## Rounding, thresholds, explainability
- Amounts quantized HALF_UP to 2dp. Fractional rounding residual (cents) adjusted
  on the largest order (never to <= 0, else next largest); qty recomputed from amount.
- Cash invariant (exact to the cent, property-tested):
  buys - sells = cash_to_invest - (cash_after - cash_before).
- min_trade_amount = 1.00 (configurable, portfolio currency): smaller diffs are
  skipped and reported in plan.skipped with reason BELOW_MIN_TRADE.
  drift_tolerance_pct default 0 (exact), configurable. Skipped if
  abs(diff) < min_trade_amount OR abs(diff) <= drift_tolerance_pct * target_value.
  Boundary: abs(diff) == min_trade_amount DOES generate an order.
- Exception: EXIT_POSITION (target 0%) always sells, even below min_trade_amount.
- Every order includes current_weight_pct, target_weight_pct and reason:
  NEW_POSITION | UNDERWEIGHT | OVERWEIGHT | EXIT_POSITION.
- Plan also carries warnings[] (ZERO_PRICE, NO_TRADEABLE_STOCKS, BELOW_ONE_SHARE)
  and skipped[] with reasons.

## Prices, currency, symbols
- Price is a PriceSnapshot(symbol, price, currency, observed_at), never a bare Decimal.
  Stock.current_price(snapshot) validates symbol+currency match.
- Freshness: application layer rejects snapshots older than TTL (default 15 min
  for stocks, configurable, injected Clock for tests) -> StalePriceError, no plan.
  Domain knows nothing about market hours; that belongs to the provider.
- Single currency per portfolio (ISO 4217, Money VO carries it).
  Mixed currencies -> MixedCurrencyError. FX conversion happens in the price
  provider adapter (infrastructure), never in the domain. v1: 2-decimal currencies only.
- Symbol VO: trim + uppercase, ^[A-Z0-9.\-]{1,12}$. Duplicate allocation symbols ->
  InvalidAllocationError. Duplicate holdings -> merged (one position per symbol).
  Unknown but valid symbol -> PriceUnavailableError from provider.
- Zero price: excluded from trading, warning ZERO_PRICE, target redistributed
  proportionally among tradeable stocks (ZeroPricePolicy; KeepAsCashPolicy alternative).
  All zero -> empty orders + NO_TRADEABLE_STOCKS. Negative price -> InvalidPriceError.
  Missing snapshot -> PriceUnavailableError. Never divide by zero.

## Reallocation, idempotency, splits
- set_allocation() replaces atomically (validates first), allocation_version += 1.
  rebalance is stateless: current holdings vs current allocation, always.
- Convergence property (required test): applying the plan and rebalancing again
  with identical snapshots yields ZERO orders (fractional and whole).
  Also property-test: sells never exceed holdings; cash invariant holds.
- Splits/corporate actions are OUT OF SCOPE. Documented invariant: holdings and
  prices are assumed adjusted to the same corporate-action state; adjustment
  belongs to a future infrastructure module, never to rebalance().

## Extensibility (interview talking points, implemented now)
- Asset Protocol (symbol, currency, asset_class); Stock is its first implementation.
  Holding is generic over Asset. Adding a Bond/Fund = new class + provider adapter.
- PriceProvider is batch: get_snapshots(assets) -> dict[Symbol, PriceSnapshot].
- Complexity O(n + m), single pass with dict lookups, no nested loops, no N+1.
- Real market-data adapter (Yahoo/broker) lives in infrastructure with timeout/
  retry/cache; InMemoryPriceProvider for tests and demo (fresh timestamps).
```

Con esto el prompt deja de tener preguntas abiertas: quien lo ejecute (tú o un LLM) ya no tiene que adivinar nada, y el README puede limitarse a *explicar* estas decisiones con el ejemplo numérico.

---

## User

Perfecto, dame el prompt completo.

---

## Assistant (Cursor agent)

Aquí está el prompt completo, actualizado y con todas las decisiones ya respondidas:

```markdown
# ROL

Actúa como Senior Software Engineer / Tech Lead especializado en fintech,
arquitectura limpia/hexagonal, principios SOLID, patrones de diseño, testing
automatizado y productos full-stack con FastAPI, MySQL y Vue 3.

Escribe código de producción claro, simple y mantenible. Prioriza legibilidad,
correctitud financiera y tests por sobre la sofisticación innecesaria
(KISS, YAGNI). No reabras las decisiones que ya están cerradas en este prompt.

---

# CONTEXTO

Estoy postulando a Fintual. Debo entregar un repositorio público en GitHub que
resuelva este desafío:

> You're building a portfolio management module, part of a personal investments
> and trading app.
>
> - Construct a simple Portfolio class that has a collection of Stocks. Assume
>   each Stock has a "Current Price" method that receives the last available price.
> - The Portfolio class has a collection of "allocated" Stocks that represents
>   the distribution of the Stocks the Portfolio is aiming (i.e. 40% META,
>   60% AAPL).
> - Provide a portfolio rebalance method to know which Stocks should be sold
>   and which ones should be bought to have a balanced Portfolio based on the
>   portfolio's allocation.
> - Add documentation/comments to understand your thinking process and solution.
> - If you use LLMs that's ok, but you must share the conversations.

---

# OBJETIVO

Construir un monorepo completo con:

1. **Núcleo de dominio puro en Python**, sin dependencias de frameworks, BD ni red.
   Esta es la respuesta principal a la entrevista técnica.
2. **Casos de uso de aplicación** que coordinan dominio, precios y persistencia.
3. **API REST con FastAPI**.
4. **Persistencia en MySQL 8**, detrás de Repository + Unit of Work.
5. **Frontend en Vue 3 + TypeScript**, Composition API, Pinia y Vue Router.
6. Tests unitarios, de integración y E2E.
7. Docker, GitHub Actions, documentación completa y conversaciones LLM compartidas.

El revisor debe entender el negocio leyendo principalmente:

- `backend/app/domain/portfolio.py`
- el README
- los tests del dominio

---

# MODELO DE DOMINIO

Todo el código, nombres, commits y documentación técnica van en inglés.
La UI va en español.

## Value Objects e identidad

- `Symbol`
  - Inmutable.
  - Normaliza con trim + uppercase.
  - Regex: `^[A-Z0-9.\-]{1,12}$` (acepta p.ej. `BRK.B`).
  - Símbolo inválido → excepción de dominio.

- `Money`
  - `amount: Decimal`, `currency: str`.
  - Inmutable, cuantizado a 2 decimales con `ROUND_HALF_UP`.
  - v1 soporta solo monedas de 2 decimales: `USD`, `EUR`, `GBP`.
  - Otra moneda → `UnsupportedCurrencyError`.
  - Operaciones entre monedas distintas → `MixedCurrencyError`.

- `Percentage`
  - Valor en puntos porcentuales: `Decimal("40")` significa 40%.
  - Rango válido: `0 <= value <= 100`.
  - Cuantizado a máximo 4 decimales.
  - Negativo → excepción de dominio. No existe short selling en este módulo.

- `Asset` (Protocol mínimo)
  - `symbol: Symbol`
  - `currency: str`
  - `asset_class: str`
  - `Stock` es la primera implementación (`asset_class = "STOCK"`).
  - Futuro: agregar Bond/Fund debe requerir una clase nueva y un adaptador
    de precios, sin modificar `Portfolio.rebalance()`.

- `Stock`
  - Inmutable: `symbol`, `currency`.
  - No guarda precio mutable.
  - Método requerido por el enunciado:
    `current_price(snapshot: PriceSnapshot) -> Decimal`
    Valida que el snapshot corresponda al símbolo y a la moneda del stock.
  - Método `value(quantity, snapshot) -> Money`.

- `PriceSnapshot`
  - `symbol: Symbol`
  - `price: Decimal`
  - `currency: str`
  - `observed_at: datetime` timezone-aware en UTC.
  - Precio cuantizado a 8 decimales.
  - El precio viene como snapshot externo; un número suelto no es válido en el dominio.

- `Holding`
  - `asset: Asset`
  - `quantity: Decimal`, hasta 8 decimales.
  - En modo `WHOLE`, la cantidad debe ser entera.
  - Cantidad negativa → `InvalidQuantityError`.
  - Cantidad efectivamente cero se trata como posición inexistente.
  - Invariante: máximo una posición por símbolo dentro del portafolio.

- `Allocation`
  - Mapa `Symbol -> Percentage`.
  - Sin símbolos duplicados.
  - La suma debe ser 100 puntos porcentuales.
  - Tolerancia de suma: diferencia absoluta `<= Decimal("0.0001")`.
  - Si está dentro de la tolerancia pero no es exacta, se normaliza
    proporcionalmente para calcular objetivos y se documenta.
  - Si está fuera de la tolerancia → `InvalidAllocationError`.
  - Asignación ausente ≠ asignación vacía:
    - ausente → `AllocationNotDefinedError`
    - presente pero inválida → `InvalidAllocationError`

## Portfolio

El agregado principal:

- `id`
- `name`
- `currency`
- `share_mode: ShareMode`
- `cash: Money` — siempre `>= 0`
- `holdings`
- `allocation: Allocation | None`
- `allocation_version: int`

Métodos mínimos:

- `total_value(snapshots) -> Money`
  - `cash + Σ(quantity × current_price)`
  - Si falta el precio de una posición → `PriceUnavailableError`.
  - Nunca genera un cálculo parcial silencioso.

- `set_allocation(allocation)`
  - Valida completamente antes de reemplazar.
  - El reemplazo es atómico.
  - Incrementa `allocation_version` solo si la validación pasa.

- `deposit(amount: Money)`
  - Monto debe ser `> 0` y de la misma moneda.
  - Si no → `InvalidAmountError`.

- `upsert_holding(asset, quantity)` o equivalente
  - Cantidad negativa → error.
  - Cantidad cero elimina/no crea la posición.
  - Si ya existe el símbolo, reemplaza/suma según la semántica que definas
    y documentes; internamente debe quedar una sola posición por símbolo.
  - En modo `WHOLE`, rechaza cantidades fraccionarias.

- `rebalance(...) -> RebalancePlan`
  - Puro respecto del portafolio: calcula, no muta, no ejecuta trades,
    no persiste nada.
  - Firma orientativa:

    ```python
    def rebalance(
        self,
        snapshots: Mapping[Symbol, PriceSnapshot],
        *,
        now: datetime,
        mode: RebalanceMode = RebalanceMode.FULL,
        cash_to_invest: Money | None = None,
        config: RebalanceConfig = RebalanceConfig.DEFAULT,
    ) -> RebalancePlan:
        ...
    ```

## RebalancePlan y órdenes

`RebalancePlan` debe contener:

- `orders: list[RebalanceOrder]`
- `warnings: list[RebalanceWarning]`
- `skipped: list[SkippedSymbol]`
- `mode`
- `share_mode`
- `currency`
- `cash_before: Money`
- `cash_to_invest: Money`
- `unallocated_cash: Money` — caja hipotética después del plan
- `calculated_at: datetime`
- `expires_at: datetime` — `calculated_at + max_price_age`

`RebalanceOrder` debe contener:

- `symbol`
- `side`: `BUY | SELL`
- `quantity: Decimal`
- `amount: Money`
- `price: Decimal`
- `current_weight_pct: Decimal`
- `target_weight_pct: Decimal`
- `reason`: `NEW_POSITION | UNDERWEIGHT | OVERWEIGHT | EXIT_POSITION`

`RebalanceWarning` debe contener al menos:

- `code`
- `symbol | None`
- `message`

Códigos de warning requeridos:

- `ZERO_PRICE`
- `NO_TRADEABLE_STOCKS`
- `NO_FUNDS`
- `BELOW_ONE_SHARE`

`SkippedSymbol` debe contener:

- `symbol`
- `reason`: `BELOW_MIN_TRADE | BELOW_DRIFT_TOLERANCE | BELOW_ONE_SHARE`
- `diff_amount: Money`

Las órdenes se devuelven en orden determinista:
primero `SELL`, después `BUY`, y dentro de cada grupo por símbolo.

---

# DECISIÓN CENTRAL: FRACCIONARIAS VS. ENTERAS

Esta es la decisión más importante del proyecto. Implementar ambas desde el
inicio, compartiendo el cálculo de objetivos.

## Modo FRACTIONAL (default)

- Cantidades fraccionarias permitidas.
- El **monto manda**: la orden debe alcanzar exactamente el valor objetivo.
- Conversión:
  - `quantity = diff_amount / price`
  - Cantidad cuantizada a 8 decimales con `ROUND_HALF_UP`.
- Permite llegar exactamente a 40%/60%.
- Permite portafolios pequeños:
  con $100 de base y una acción de $600, se puede comprar una fracción.
- Es el modo default porque el enunciado solo define porcentajes, sin lotes mínimos,
  y porque encaja con invertir desde montos pequeños.

## Modo WHOLE

- Solo cantidades enteras de acciones.
- La **cantidad manda**; el monto se deriva de ella.
- Cálculo:
  - `target_quantity = floor(target_amount / price)`
  - `delta_quantity = target_quantity - current_quantity`
  - Si delta es positivo → BUY; si es negativo → SELL.
- Nunca redondear hacia arriba una compra: una compra que supera el objetivo
  simplemente porque no cabe es incorrecta.
- Si el objetivo no alcanza para una acción:
  - 0 órdenes para ese símbolo
  - warning `BELOW_ONE_SHARE`
  - el dinero queda en `unallocated_cash`
- Puede quedar caja residual permanente menor que el precio de una acción.
- Puede sobre-vender respecto de la diferencia teórica porque el objetivo
  entero es `floor(target / price)`. Documentar este efecto.
- Las cantidades del portafolio en modo WHOLE deben validarse como enteras.

## Ejemplo obligatorio en tests

Base/cash inicial: $1.000  
Asignación: META 40%, AAPL 60%  
META = $350, AAPL = $200

### FRACTIONAL

- BUY META 1.14285714 → $400
- BUY AAPL 3 → $600
- `unallocated_cash = $0`

### WHOLE

- META objetivo $400 → `floor(400 / 350) = 1` → BUY 1 META = $350
- BUY 3 AAPL = $600
- `unallocated_cash = $50`

## Ejemplo clásico FRACTIONAL del enunciado

- META = $100, AAPL = $200
- Holdings: 6 META ($600), 2 AAPL ($400)
- Total: $1.000
- Asignación: META 40%, AAPL 60%
- Resultado:
  - SELL 2 META → $200
  - BUY 1 AAPL → $200

En WHOLE este ejemplo coincide porque todos los valores son divisibles.

Ambos modos deben compartir un único cálculo de:

- valor actual
- valor objetivo
- diferencia objetivo − actual

La diferencia entre modos debe estar solo en la conversión a cantidad,
preferiblemente mediante estrategias pequeñas e intercambiables.

---

# ALGORITMO DE REBALANCEO

Implementar exactamente esta lógica:

1. Validar `cash_to_invest`
   - `None` significa cero.
   - Negativo → `InvalidAmountError`.
   - Moneda distinta a la del portafolio → `MixedCurrencyError`.

2. Validar que exista asignación.
   - Sin asignación → `AllocationNotDefinedError`.

3. Reunir todos los símbolos involucrados:
   - símbolos con holdings
   - símbolos con asignación positiva
   - símbolos con asignación 0% que tengan posición

4. Validar snapshots para todos los símbolos requeridos:
   - snapshot faltante → `PriceUnavailableError`
   - `observed_at` naive o futura → `InvalidPriceSnapshotError`
   - snapshot más viejo que `config.max_price_age` → `StalePriceError`
   - símbolo o moneda inconsistentes → `InvalidPriceSnapshotError`
   - precio `< 0` → `InvalidPriceError`
   - precio `== 0` → símbolo no operable, warning `ZERO_PRICE`

5. Calcular la base:

   ```text
   total_value = cash_before + valor de holdings con precio válido
   base = total_value + cash_to_invest
   ```

   Un holding con precio cero aporta $0. Nunca dividir por cero.

6. Si `base == 0`:
   - Devolver plan sin órdenes.
   - Agregar warning `NO_FUNDS` si aplica.
   - No lanzar error por división por cero.
   - `unallocated_cash = 0`.

7. Determinar objetivos efectivos:
   - Usar la política de precio cero configurada (ver abajo).
   - Para cada símbolo operable:
     - `target_amount = base × effective_target_pct`
     - `current_amount = quantity × price`
     - `diff = target_amount − current_amount`
   - Símbolos operables con holding pero sin asignación o con 0%:
     - objetivo = 0
     - deben venderse completos, salvo que su precio sea cero.
   - Símbolos con precio cero:
     - nunca BUY
     - nunca SELL
     - quedan fuera del cálculo operable.

8. Cuantizar `current_amount`, `target_amount` y `diff` a 2 decimales
   con `ROUND_HALF_UP` antes de decidir órdenes.

9. Aplicar umbrales:
   - `RebalanceConfig.min_trade_amount` default: `Decimal("1.00")`
     en unidades de la moneda del portafolio.
   - `RebalanceConfig.drift_tolerance_pct` default: `Decimal("0")`.
   - Omitir una orden si:
     - `abs(diff) < min_trade_amount`, o
     - el objetivo es positivo y
       `abs(diff) <= drift_tolerance_pct × target_amount`.
   - Si `abs(diff) == min_trade_amount`, sí se genera orden.
   - Registrar el símbolo en `skipped` con su motivo.
   - **Excepción:** `EXIT_POSITION` siempre vende toda la posición operable,
     aunque su valor sea menor que `min_trade_amount`, para no dejar polvo.

10. Convertir diferencia a orden según `share_mode`:
    - FRACTIONAL: monto manda.
    - WHOLE: cantidad objetivo con `floor` manda.

11. Aplicar el modo:

    ### FULL (default)
    - Generar BUY y SELL necesarios para llegar al objetivo.
    - El cash existente y `cash_to_invest` forman parte de la base.
    - Si el dinero nuevo alcanza para corregir el desbalance sin vender,
      el cálculo naturalmente no generará SELL innecesarios.

    ### INVEST_ONLY
    - Nunca generar SELL.
    - Solo BUY para símbolos bajo objetivo.
    - El total de compras no puede superar:
      `cash_before + cash_to_invest`.
    - Si no alcanza para todos los BUY teóricos:
      - escalar las compras fraccionarias proporcionalmente a la caja disponible;
      - en modo WHOLE, convertir cada compra escalada con `floor`;
      - lo que sobre queda en `unallocated_cash`.

12. Ajuste de centavos en modo FRACTIONAL:
    - Después de cuantizar montos, puede existir un residual de pocos centavos.
    - Ajustar ese residual sobre la orden de mayor monto absoluto,
      nunca dejándola en cero o negativa; si ocurre, usar la siguiente.
    - Recalcular su cantidad desde el monto ajustado.
    - La invariante de caja debe cumplirse al centavo exacto con las
      órdenes finales emitidas.

13. Calcular caja resultante:

    ```text
    unallocated_cash =
        cash_before
        + cash_to_invest
        + Σ SELL amounts
        − Σ BUY amounts
    ```

    Invariante obligatoria:

    ```text
    Σ BUY − Σ SELL =
        cash_to_invest − (unallocated_cash − cash_before)
    ```

    También debe cumplirse siempre:

    ```text
    unallocated_cash >= 0
    ```

14. Construir el plan con pesos actuales/objetivo, motivos, warnings,
    omitidos, timestamps y orden determinista.

15. `expires_at = calculated_at + config.max_price_age`.
    El plan es una recomendación calculada con esos snapshots; no garantiza
    precios futuros de ejecución.

---

# ESCENARIOS DE NEGOCIO OBLIGATORIOS

## 1. El precio baja, pero sigue siendo > 0

Es un caso normal.

- El peso actual cae.
- El plan compra más de esa acción.
- Financia esa compra vendiendo las sobreponderadas, en modo FULL.

Test requerido:

- META cae 50%.
- El plan compra META y vende AAPL para volver al objetivo.

## 2. El precio llega a 0

Ejemplos: quiebra, suspensión, delisting o dato inválido de precio cero.

Reglas:

- Valor de mercado de la posición = $0.
- No se genera SELL: vender a $0 no recupera dinero.
- No se genera BUY.
- Se agrega warning `ZERO_PRICE` con el símbolo.
- La acción queda explícitamente no operable en ese cálculo.

Política default `ProportionalRedistributionPolicy`:

- El porcentaje objetivo de la acción en cero se redistribuye
  proporcionalmente entre las demás acciones asignadas y operables
  con porcentaje positivo.
- Ejemplo:
  - META 40% con precio 0
  - AAPL 30%
  - MSFT 30%
  - Resultado efectivo: AAPL 50%, MSFT 50%

Política alternativa intercambiable `KeepAsCashPolicy`:

- El porcentaje de la acción en cero no se redistribuye.
- Ese dinero queda como `unallocated_cash`.

Si todas las acciones asignadas positivamente tienen precio cero:

- Las posiciones operables fuera de la asignación igual pueden venderse
  como `EXIT_POSITION`.
- No se generan BUY.
- Se agrega warning `NO_TRADEABLE_STOCKS`.
- El efectivo disponible queda en `unallocated_cash`.

Probar ambas políticas.

## 3. Precio negativo

En acciones, un precio negativo es imposible por responsabilidad limitada:
lo máximo que puede perder una acción es el 100% de su valor.

Por tanto:

- Se trata como error grave de datos del proveedor.
- Lanzar `InvalidPriceError`.
- No generar ningún plan parcial.
- La API responde 422.
- Registrar log de error en la capa de aplicación/infraestructura.

Regla general:

- `diff < 0` en el resultado es válido: significa SELL.
- Valores negativos en los datos de entrada son inválidos.

## 4. Precio no disponible, vencido o inválido

- Sin snapshot → `PriceUnavailableError`.
- Snapshot vencido → `StalePriceError`.
- Snapshot futuro, naive o inconsistente → `InvalidPriceSnapshotError`.
- Nunca rebalancear con información parcial o corrupta.
- La API mapea:
  - no disponible/vencido → 409
  - snapshot inválido → 422

`max_price_age` default: 15 minutos para stocks, configurable.
El dominio no conoce horarios de mercado: solo compara `observed_at`
contra el `now` inyectado. Abrir/cerrar mercado es responsabilidad del proveedor.

## 5. Cliente nuevo / onboarding

Estados explícitos y testeados:

### a) Sin asignación definida

- `rebalance()` → `AllocationNotDefinedError`.
- Mensaje de negocio: el cliente debe definir primero su perfil/asignación.

### b) Con asignación, pero sin dinero

- `total_value == 0`
- `cash_before == 0`
- `cash_to_invest == 0`
- Resultado: plan sin órdenes, sin error.
- Warning `NO_FUNDS`.

### c) Primer depósito

Vía `deposit(amount)` o `cash_to_invest=amount`:

- Portafolio vacío.
- Asignación 40/60.
- Depósito $1.000.
- Resultado FRACTIONAL:
  - BUY META por $400
  - BUY AAPL por $600

### d) Depósitos posteriores

- El nuevo dinero aumenta la base.
- En modo FULL se usa primero dentro del cálculo neto para corregir
  desbalances, minimizando ventas innecesarias.
- En modo INVEST_ONLY solo se compra, sin vender.

Depósito o `cash_to_invest <= 0`, según corresponda:

- depósito debe ser estrictamente `> 0`
- `cash_to_invest` puede ser cero, pero nunca negativo

## 6. Validaciones de entrada

- Porcentaje de asignación `< 0` → `InvalidAllocationError`.
- Porcentaje `== 0` → válido: objetivo cero / venta total si hay posición operable.
- Suma distinta de 100 fuera de tolerancia → `InvalidAllocationError`.
- Asignación vacía → inválida si se intenta definir; ausencia → error específico.
- Cantidad `< 0` → `InvalidQuantityError`.
- Cantidad `== 0` → posición inexistente.
- Precio `< 0` → `InvalidPriceError`.
- Precio `== 0` → no operable + warning, no excepción.
- Cash negativo → `InvalidAmountError` o excepción de `Money`/dominio equivalente.
- Monedas mezcladas → `MixedCurrencyError`.
- Símbolos duplicados en asignación → `InvalidAllocationError`.
- Símbolos duplicados en holdings de entrada → consolidar en una posición.
- `SELL` nunca puede superar la cantidad poseída.
- Portafolio ya balanceado → plan sin órdenes.

## 7. Cambio de asignación

- `set_allocation()` reemplaza completamente la asignación anterior.
- Incrementa `allocation_version` tras validar.
- `rebalance()` siempre calcula desde cero:
  holdings actuales contra asignación actual.
- No reutilizar planes anteriores.
- Una acción deja de estar asignada → si es operable, se vende completa.

## 8. Idempotencia / convergencia

Propiedad obligatoria:

> Aplicar hipotéticamente el plan al portafolio y volver a rebalancear
> con los mismos snapshots debe producir cero órdenes.

Debe valer para:

- FRACTIONAL
- WHOLE
- FULL
- INVEST_ONLY (tras aplicar las compras, no debe quedar otra compra nueva)

Los warnings pueden repetirse; las órdenes no.

## 9. Comisiones, impuestos y ejecución

Decisión cerrada para v1:

- Sin comisiones.
- Sin spread.
- Sin impuestos.
- Sin integración con bróker.
- `rebalance()` solo recomienda; no ejecuta.
- No agregar configuración de fees sin uso.
- Documentar en README que una futura `FeePolicy` debería afectar
  el efectivo recibido por ventas antes de financiar compras.
- Documentar slippage: si el precio real al ejecutar se desvía de forma
  relevante, el plan debe descartarse o recalcularse.

## 10. Splits y acciones corporativas

Fuera de alcance en v1.

Invariante documentada:

- Holdings y precios se asumen ajustados al mismo estado corporativo.
- Un split futuro debe ajustarse en infraestructura antes del cálculo.
- El dominio de rebalanceo no intenta detectar splits comparando precios.

Documentarlo como limitación conocida y mejora futura.

---

# INVARIANTES QUE DEBEN CUMPLIRSE SIEMPRE

1. Ningún cálculo divide por cero ni por precio cero.
2. `Σ porcentajes asignados ≈ 100%`.
3. Ningún porcentaje, precio de entrada, cantidad, cash ni depósito es negativo.
4. Ninguna venta supera la cantidad poseída.
5. `unallocated_cash >= 0`.
6. La invariante de caja se cumple al centavo.
7. En FRACTIONAL sin restricciones, el plan lleva el portafolio al objetivo exacto.
8. En WHOLE, cada posición objetivo queda como máximo a menos de una acción
   del objetivo fraccionario teórico.
9. Rebalancear dos veces aplicando el plan produce cero órdenes la segunda vez.
10. El cálculo es determinista para iguales snapshots, `now` y configuración.
11. Acciones con precio cero nunca generan órdenes.
12. Sin asignación, precio faltante, precio vencido o precio negativo:
    no se devuelve un plan parcial.

---

# ARQUITECTURA Y PATRONES

Arquitectura hexagonal / Clean Architecture.

## Backend

```text
backend/
  app/
    domain/
      portfolio.py
      stock.py
      asset.py
      money.py
      percentage.py
      symbol.py
      price_snapshot.py
      allocation.py
      holding.py
      rebalance_plan.py
      rebalance_config.py
      exceptions.py
      policies.py
    application/
      ports/
        price_provider.py
        portfolio_repository.py
        unit_of_work.py
        clock.py
      use_cases/
        create_portfolio.py
        set_allocation.py
        deposit_cash.py
        upsert_holding.py
        calculate_rebalance.py
      errors.py
    infrastructure/
      persistence/
        models.py
        sqlalchemy_portfolio_repository.py
        sqlalchemy_unit_of_work.py
        mappers.py
      pricing/
        in_memory_price_provider.py
        market_data_price_provider.py
      clock.py
    api/
      schemas.py
      dependencies.py
      routes/
        portfolios.py
        allocations.py
        holdings.py
        rebalances.py
      error_handlers.py
      main.py
  tests/
    unit/
    integration/
    e2e/
  alembic/
```

`market_data_price_provider.py` puede ser un adaptador real mínimo o un stub
bien documentado, pero la interfaz debe estar completa. El proveedor por
defecto en demo/tests es `InMemoryPriceProvider`.

## Frontend

```text
frontend/
  src/
    components/
      AllocationForm.vue
      HoldingsTable.vue
      RebalanceOrdersTable.vue
      RebalanceWarnings.vue
      DepositForm.vue
      PortfolioSummary.vue
    views/
      PortfolioListView.vue
      PortfolioDetailView.vue
      OnboardingView.vue
    stores/
      portfolios.ts
    composables/
      usePortfolio.ts
      useRebalance.ts
      useAllocationForm.ts
      formatMoney.ts
    services/
      apiClient.ts
      portfolioService.ts
    types/
      portfolio.ts
      rebalance.ts
    router/
      index.ts
    App.vue
    main.ts
  tests/
    unit/
    e2e/
```

## Patrones y principios exigidos

Aplicar solo donde aporten valor y explicarlo brevemente en el README:

- **SOLID**
  - SRP: dominio calcula, aplicación coordina, infraestructura persiste/fetchea precios, API expone.
  - OCP: estrategias de rebalanceo, conversión fraccionaria/entera y políticas de precio cero intercambiables.
  - LSP: cualquier `PriceProvider` o repositorio cumple el mismo contrato.
  - ISP: puertos pequeños (`PriceProvider`, `PortfolioRepository`, `Clock`).
  - DIP: dominio y aplicación dependen de abstracciones.
- **Strategy**
  - `RebalanceStrategy` o estrategias equivalentes para FULL/INVEST_ONLY si la separación lo justifica.
  - Conversión FRACTIONAL vs. WHOLE.
  - `ZeroPricePolicy`: `ProportionalRedistributionPolicy` y `KeepAsCashPolicy`.
- **Repository + Unit of Work**
  - Puerto `PortfolioRepository`.
  - Implementación MySQL con SQLAlchemy.
  - Transacciones en casos de uso mutantes.
- **Dependency Injection**
  - Vía `Depends` de FastAPI en API.
  - Inyección manual explícita en application services/tests.
- **DTOs**
  - Pydantic v2 separados de entidades de dominio y modelos SQLAlchemy.
- **Value Objects inmutables**
  - `Symbol`, `Money`, `Percentage`, `PriceSnapshot`.
- **Ports & Adapters**
  - `PriceProvider.get_snapshots(assets) -> dict[Symbol, PriceSnapshot]`
  - Batch obligatorio: prohibido resolver precios con N+1 en el flujo principal.
- **Clock inyectable**
  - Nada de llamar `datetime.now()` disperso en lógica testeable.
- **Excepciones de dominio propias**
  - Mapeadas a HTTP en un solo lugar.
- **Mappers**
  - Modelo de persistencia ↔ dominio en infraestructura.

Complejidad esperada del rebalanceo: `O(n + m)` usando diccionarios por símbolo.
Está prohibido usar búsquedas anidadas cuadráticas sobre holdings/asignación.

---

# BACKEND: API Y PERSISTENCIA

## Endpoints mínimos

```text
GET    /health
POST   /portfolios
GET    /portfolios
GET    /portfolios/{portfolio_id}
PUT    /portfolios/{portfolio_id}/allocation
POST   /portfolios/{portfolio_id}/deposits
PUT    /portfolios/{portfolio_id}/holdings/{symbol}
POST   /portfolios/{portfolio_id}/rebalances/calculate
```

### Crear portafolio

Request:

```json
{
  "name": "Growth",
  "currency": "USD",
  "share_mode": "FRACTIONAL"
}
```

### Definir asignación

Request:

```json
{
  "allocations": [
    { "symbol": "META", "percentage": "40" },
    { "symbol": "AAPL", "percentage": "60" }
  ]
}
```

### Depositar

```json
{ "amount": "1000.00", "currency": "USD" }
```

### Upsert de holding manual (demo/posición inicial)

```json
{ "quantity": "6", "currency": "USD" }
```

Validar entero/fraccionario según `share_mode`.

### Calcular rebalanceo

```json
{
  "mode": "FULL",
  "cash_to_invest": "0.00"
}
```

- No muta el portafolio.
- No persiste el plan.
- Usa el `PriceProvider` configurado en batch.
- Respeta TTL de precios con el `Clock` de infraestructura.
- Devuelve plan completo con órdenes, warnings, skipped y caja resultante.

## Precisión en JSON

- Dinero, precios, cantidades y porcentajes viajan como **strings decimales**
  en JSON para evitar pérdida por `float`.
- Pydantic usa `Decimal`.
- Frontend conserva strings en tipos de API y solo convierte para mostrar
  o validar visualmente.
- Nunca usar `float` para dinero en backend.

## Errores HTTP

Un solo mapeo centralizado:

- `404` → recurso inexistente
- `409` → `AllocationNotDefinedError`, `PriceUnavailableError`, `StalePriceError`
- `422` → validaciones Pydantic y resto de excepciones de dominio:
  `InvalidAllocationError`, `InvalidPriceError`,
  `InvalidPriceSnapshotError`, `InvalidQuantityError`,
  `InvalidAmountError`, `MixedCurrencyError`,
  `UnsupportedCurrencyError`, `InvalidSymbolError`
- `500` → error inesperado, sin filtrar detalles internos

Respuestas de error con estructura consistente:

```json
{
  "error": {
    "code": "INVALID_ALLOCATION",
    "message": "Allocation percentages must sum to 100"
  }
}
```

## MySQL

- MySQL 8, InnoDB, `utf8mb4`.
- Migraciones con Alembic.
- Modelos SQLAlchemy 2.0 separados del dominio.
- Campos monetarios de órdenes/cash: `DECIMAL(18,2)`.
- Cantidades y precios: `DECIMAL(20,8)`.
- Porcentajes: `DECIMAL(9,4)`.
- Moneda: `CHAR(3)`.
- `share_mode`: CHECK `IN ('FRACTIONAL','WHOLE')`.
- `currency`: CHECK `IN ('USD','EUR','GBP')` en v1.
- `cash >= 0`.
- `quantity > 0` en filas persistidas de holdings.
- `percentage BETWEEN 0 AND 100`.
- `allocation_version >= 0`.
- Unique `(portfolio_id, symbol)` en holdings.
- Unique `(portfolio_id, symbol)` en allocations.
- Índices por `portfolio_id`.
- FKs con `ON DELETE CASCADE` desde portafolio a holdings/allocations.
- Repositorio debe cargar portafolio + holdings + allocation sin N+1.

Tablas mínimas:

```text
portfolios
portfolio_holdings
portfolio_allocations
```

Columnas de auditoría mínimas: `id`, `created_at`, `updated_at` con UTC.

Los snapshots de precios no se persisten en v1.

## Proveedor de precios demo

`InMemoryPriceProvider`:

- Mapa determinístico de símbolos demo: META, AAPL, MSFT y al menos uno más.
- Precios en USD por defecto.
- Cada llamada genera snapshots con `observed_at = clock.now()` para que el
  flujo demo no nazca vencido.
- Proveedores custom de tests pueden devolver snapshots viejos, futuros,
  cero, negativos o faltantes para cubrir errores.
- Un adaptador de mercado real queda en infraestructura, con timeout/retry/cache
  básicos si se implementa; el dominio nunca llama HTTP.

---

# FRONTEND

Stack:

- Vue 3 + Vite + TypeScript estricto
- `<script setup>`
- Composition API
- Pinia
- Vue Router
- ESLint + Prettier
- Vitest + Vue Test Utils
- Playwright

## Funcionalidades

1. Crear portafolio:
   - nombre
   - moneda (USD/EUR/GBP)
   - modo de acciones: FRACTIONAL default / WHOLE
   - explicar en la UI, en una línea, la diferencia práctica

2. Onboarding:
   - definir asignación con filas dinámicas agregar/quitar
   - símbolo y porcentaje por fila
   - primer depósito

3. Detalle del portafolio:
   - cash y valor total cuando haya precios vía respuesta de cálculo/portfolio
   - tabla de holdings: símbolo, cantidad, precio si viene del cálculo,
     valor y peso actual
   - tabla asignación: peso objetivo vs. peso actual y drift
   - formulario manual de holding para cargar posiciones demo
   - formulario de depósito: debe ser `> 0`

4. Rebalanceo:
   - selector FULL / INVEST_ONLY
   - campo opcional “new money to invest”
   - botón calcular
   - tabla de órdenes:
     - BUY en verde
     - SELL en rojo
     - cantidad, monto, precio
     - peso actual, peso objetivo y motivo
   - warnings en amarillo/ámbar
   - símbolos omitidos con motivo
   - `unallocated_cash` visible, especialmente en modo WHOLE

## Validaciones frontend (además de backend y dominio)

- Sin porcentajes negativos.
- Sin símbolos vacíos o duplicados; normalizar a mayúsculas.
- La suma de asignación debe ser 100% en vivo.
- Botón de guardar asignación deshabilitado si la suma no calza.
- Sin porcentajes sobre 100.
- Depósito debe ser `> 0`.
- En modo WHOLE, cantidad de holding debe ser entera.
- Mensajes de error claros en español.
- Manejar estados:
  - loading
  - error de API con mensaje del backend
  - vacío: “Aún no tienes inversiones”
  - sin asignación
  - sin fondos

## Arquitectura frontend

- Componentes presentacionales reciben props y emiten eventos.
- Pinia store coordina estado y llamadas; no mezclar fetch dentro de componentes hijos.
- `services/` concentra el cliente HTTP tipado.
- Composables para formularios y para el flujo de cálculo cuando aporten reuso/testeabilidad.
- Tipos TypeScript generados manualmente alineados a los DTOs, con decimales como `string`.
- Formateo monetario con `Intl.NumberFormat` según moneda.

---

# STACK Y CALIDAD

Backend:

- Python 3.12
- FastAPI
- Pydantic v2
- SQLAlchemy 2.0
- Alembic
- MySQL 8
- pytest, pytest-cov
- Hypothesis para propiedades del dominio si se integra sin fricción;
  si no, generación aleatoria parametrizada equivalente
- Ruff (lint + format)
- mypy en modo estricto al menos para `domain/` y `application/`

Frontend:

- Vue 3, Vite, TypeScript
- ESLint + Prettier, con una única configuración de formato respetada por el repo
- Vitest + Vue Test Utils
- Playwright
- `vue-tsc` para typecheck

DevOps / DX:

- `docker-compose.yml` con `mysql`, `backend`, `frontend`
- Backend aplica migraciones al arrancar en demo o documenta el comando exacto
- Healthchecks básicos
- `.env.example` completo, sin secretos reales
- `Makefile` o scripts equivalentes:
  - `make up`
  - `make test`
  - `make lint`
  - `make typecheck`
- pre-commit con Ruff y Prettier/ESLint según corresponda
- GitHub Actions en cada push/PR:
  - backend lint + mypy + tests + cobertura
  - frontend lint + typecheck + unit tests + build
  - E2E cuando el entorno lo permita; si no, job separado/manual documentado,
    pero los E2E deben correr localmente con un comando claro

---

# TESTING OBLIGATORIO

No dar por terminada una etapa si sus tests no pasan.

## Dominio — unitarios

Casos mínimos, parametrizados donde tenga sentido:

### Cálculo base

- Ejemplo 40/60 con META $100 y AAPL $200:
  holdings 6 META / 2 AAPL → SELL 2 META, BUY 1 AAPL.
- Ya balanceado → sin órdenes.
- Acción en holdings fuera de asignación → venta total.
- Acción asignada no poseída → compra.
- Asignación 0% con posición → venta total.
- Precio baja 50% → compra esa acción vendiendo sobreponderadas.

### FRACTIONAL vs. WHOLE

- Ejemplo $1.000, META $350, AAPL $200, 40/60:
  - FRACTIONAL compra $400 exactos de META.
  - WHOLE compra 1 META por $350 y deja $50 de caja.
- WHOLE: objetivo menor que una acción → 0 órdenes + `BELOW_ONE_SHARE`.
- WHOLE: sobreponderada con venta que se pasa por el `floor` de objetivo.
- WHOLE: rechaza holding fraccionario al construir/usar el portafolio.
- FRACTIONAL: residual de centavos ajustado en la orden mayor;
  invariante de caja exacta.

### Precio cero / negativo / ausente / vencido

- Precio cero:
  - no genera orden para ese símbolo
  - warning `ZERO_PRICE`
  - redistribución proporcional 40/30/30 → 50/50
  - política `KeepAsCashPolicy` deja el porcentaje en caja
- Todas las asignadas en cero → sin BUY, `NO_TRADEABLE_STOCKS`.
- Precio cero en holding fuera de asignación → tampoco se vende.
- Precio negativo → `InvalidPriceError`, sin plan.
- Snapshot faltante → `PriceUnavailableError`, sin plan parcial.
- Snapshot vencido según TTL → `StalePriceError`.
- Snapshot futuro o naive → `InvalidPriceSnapshotError`.
- Snapshot de otra moneda → error.
- Precio positivo que baja nunca se trata como error por sí solo.

### Cliente nuevo y validaciones

- Sin asignación → `AllocationNotDefinedError`.
- Con asignación y base cero → plan vacío + `NO_FUNDS`, sin división por cero.
- Vacío + `cash_to_invest=1000`, 40/60 → BUY $400 / BUY $600.
- Vacío + depósito vía `deposit()` → mismo resultado al rebalancear.
- Depósito cero/negativo → error.
- `cash_to_invest` negativo → error.
- Porcentaje negativo → error.
- Suma 40/50 → error.
- Suma dentro de tolerancia → normalización documentada.
- Cantidad negativa → error.
- Cantidad cero → tratada como inexistente.
- Símbolo `aapl` se normaliza a `AAPL`.
- Duplicados en asignación → error.
- Duplicados en holdings → una sola posición consolidada.
- Moneda no soportada o mezclada → error.

### Umbrales, modos y propiedades

- Diferencia bajo mínimo → `skipped` con `BELOW_MIN_TRADE`, sin orden.
- Diferencia exactamente igual al mínimo → sí genera orden.
- `EXIT_POSITION` bajo mínimo → igual vende todo.
- Drift tolerance custom omitiendo diferencias dentro del rango.
- INVEST_ONLY:
  - nunca vende
  - no gasta más que cash + cash_to_invest
  - escala proporcionalmente si falta caja
- FULL con dinero nuevo suficiente → no vende si no hace falta.
- Ninguna venta supera lo poseído.
- Invariante de caja al centavo en escenarios FRACTIONAL, WHOLE,
  INVEST_ONLY, precio cero y umbrales.
- Aplicar plan → segundo rebalanceo → cero órdenes (convergencia),
  en ambos share modes.
- Property-based o aleatorio parametrizado:
  generar portafolios, asignaciones y precios válidos y verificar
  invariantes; excluir o condicionar correctamente el precio cero.
- Cambiar asignación:
  mismos holdings, nueva asignación → nuevas órdenes;
  `allocation_version` sube solo tras validación exitosa.
- Orden determinista de `orders`, `warnings` y `skipped`.

Cobertura objetivo: dominio `>= 95%`.

## Aplicación e integración

- Casos de uso con fakes en memoria y `Clock` fijo.
- `CalculateRebalance`:
  - pide snapshots en batch una sola vez por cálculo
  - propaga errores de precios sin devolver plan parcial
  - no persiste efectos al calcular
- Repositorio MySQL contra base de test aislada o Testcontainers:
  - round-trip dominio → DB → dominio
  - unique constraints
  - CHECK constraints
  - share_mode WHOLE/FRACTIONAL
  - allocation_version
  - transacción/rollback en fallo de UoW
- Migración inicial limpia desde cero.

## API — tests con TestClient

- Crear portafolio FRACTIONAL y WHOLE.
- Obtener/listar portafolios.
- Definir asignación válida y cambiarla.
- Asignación inválida → 422 con código de error consistente.
- Depósito válido, cero y negativo.
- Upsert holding válido; fraccionario en WHOLE → 422.
- Calcular rebalanceo FULL e INVEST_ONLY.
- payloads con números negativos → 422.
- portafolio inexistente → 404.
- sin asignación / precio no disponible / precio vencido → 409.
- precio negativo del proveedor demo custom → 422.
- respuesta de cálculo incluye órdenes, warnings, skipped,
  pesos actual/objetivo, motivos y `unallocated_cash`.
- decimales viajan como strings sin pérdida.

## Frontend — unit de componentes/stores/composables

Con Vitest + Vue Test Utils y API mockeada:

- AllocationForm:
  - suma distinta de 100 deshabilita guardado
  - negativos muestran error
  - duplicados se detectan
  - símbolos se normalizan a mayúsculas
  - agregar/quitar filas funciona
- DepositForm:
  - cero/negativo bloquea envío
- HoldingsTable y RebalanceOrdersTable:
  - BUY/S ELL se distinguen visualmente por side
  - warnings y skipped se renderizan
  - `unallocated_cash` se muestra
- Store Pinia:
  - crear portafolio
  - guardar asignación
  - depositar
  - calcular FULL e INVEST_ONLY
  - manejo de errores de API
  - estados loading/vacío
- Composables de validación/formato:
  - suma de porcentajes
  - formato monetario por moneda
  - validación entera en modo WHOLE

## E2E con Playwright

Flujo principal obligatorio:

1. Abrir la app.
2. Crear portafolio FRACTIONAL en USD.
3. Definir asignación META 40% / AAPL 60%.
4. Depositar 1000.
5. Calcular rebalanceo FULL.
6. Verificar BUY META $400 y BUY AAPL $600.
7. Verificar que no hay errores de validación.

Flujos adicionales deseables/obligatorios si el tiempo lo permite:

- Cambiar suma a 90/60 e intentar guardar → debe bloquearse.
- Modo WHOLE con el ejemplo META $350 → verificar caja residual visible.
- INVEST_ONLY sin ventas.

Levantar E2E contra backend/datos demo deterministas, sin depender de
APIs externas reales.

---

# DOCUMENTACIÓN

## README principal

Debe permitir que un revisor ejecute y entienda el proyecto sin ayuda:

1. Título y resumen de 5 líneas.
2. Problema y solución propuesta.
3. Cómo correr:
   - `docker compose up`
   - URLs de frontend, backend y Swagger/OpenAPI
   - variables de entorno
4. Cómo testear:
   - backend unit/integration/e2e
   - frontend unit/e2e
   - lint y typecheck
5. Arquitectura:
   - diagrama Mermaid dominio/aplicación/infraestructura/API/UI
   - explicación breve de capas y puertos
6. Proceso de pensamiento:
   - por qué snapshots en vez de precio mutable en `Stock`
   - por qué `Decimal` y nunca `float`
   - por qué FRACTIONAL default y WHOLE como estrategia
6. Tabla de decisiones y casos borde:

   | Escenario | Comportamiento | Justificación |
   |---|---|---|
   | Precio > 0 baja | Compra más | Rebanceo disciplinado |
   | Precio = 0 | No opera, warning, redistribuye o deja en cash | Evita órdenes imposibles |
   | Precio < 0 | Error, sin plan | Dato corrupto |
   | Precio ausente/vencido | Error, sin plan parcial | Seguridad |
   | Sin asignación | Error de onboarding | Falta perfil |
   | Sin fondos | Plan vacío + NO_FUNDS | Estado inicial válido |
   | Primer depósito | Solo compras | Onboarding |
   | WHOLE sin lote alcanzable | Warning + caja | Indivisibilidad |
   | Split | Fuera de alcance, invariante documentada | Capa corporativa futura |
   | Comisiones/ejecución | Fuera de alcance v1 | El método recomienda un plan |

7. Ejemplos numéricos paso a paso:
   - clásico 40/60 con $1.000
   - FRACTIONAL vs. WHOLE con META $350
   - precio cero con redistribución
   - primer depósito
8. Patrones aplicados y dónde (solo los reales; nada decorativo).
9. Complejidad `O(n + m)` y decisiones de performance (batch de precios).
10. Limitaciones honestas:
    - sin ejecución/bróker
    - sin comisiones/impuestos/spread
    - una moneda por portafolio, solo USD/EUR/GBP en v1
    - sin splits/dividendos/acciones corporativas
    - proveedor demo en memoria por defecto
    - plan válido solo al momento de cálculo (slippage)
11. Mejoras futuras:
    - bróker real y ejecución
    - comisiones e impuestos
    - fondos/bonos/cripto como nuevos `Asset`
    - multi-moneda con FX en infraestructura
    - precios reales con calendario de mercado
    - historial de planes y auditoría
12. Estructura del repo y comandos útiles.

## Código

- Docstrings en dominio que expliquen el **por qué** de decisiones no obvias:
  precio cero, fees fuera de alcance, WHOLE con `floor`, residual de centavos,
  snapshots inmutables, convergencia.
- Comentarios solo cuando agreguen intención que el código no muestra.
- OpenAPI de FastAPI con ejemplos de request/response, incluidos decimales como strings.
- Sin TODOs huérfanos sin explicación; si algo queda fuera, debe estar en README.

## Conversaciones con LLM (requisito del desafío)

- Crear `docs/llm-conversations/`.
- Incluir índice `README.md` con enlaces o archivos exportados de las
  conversaciones usadas durante el desarrollo.
- Los nombres de archivo deben ser claros y ordenados, p.ej.:
  `01-domain-design.md`, `02-fractional-vs-whole.md`.
- Al finalizar, avisar explícitamente si falta que yo agregue algún export
  manual antes de publicar el repositorio. No afirmar que están incluidos
  si todavía no existen.

---

# CONVENCIONES DE TRABAJO

- Código, identificadores, commits, branches y documentación técnica en inglés.
- UI y mensajes orientados al usuario final en español.
- Conventional Commits:
  - `feat:`, `fix:`, `test:`, `docs:`, `chore:`, `ci:`
- Commits pequeños y progresivos que muestren la evolución:
  dominio → tests → aplicación → API/DB → frontend → E2E → CI/docs.
  Nada de un único commit gigante.
- Sin código muerto, sin debug prints, sin secretos commiteados.
- Sin sobre-ingeniería: cada patrón debe poder justificarse en una frase.
- Respetar las decisiones cerradas de este prompt. Si aparece una ambigüedad
  menor no cubierta:
  - tomar la opción más simple y consistente,
  - documentarla en el README,
  - no bloquear el trabajo preguntando.

---

# FORMA DE TRABAJO

Trabajar autónomamente por etapas. Después de cada etapa:

1. Ejecutar los tests/format/lint que correspondan.
2. Mostrar resultados reales.
3. Corregir fallos antes de avanzar.

Orden obligatorio:

1. **Dominio puro + tests unitarios**
   - Value Objects, Stock, Holding, Allocation, Portfolio.
   - Rebanceo FRACTIONAL y WHOLE, políticas de precio cero, umbrales, modos.
2. **Aplicación**
   - Puertos, casos de uso, configuración, Clock, proveedor en memoria.
   - Tests de casos de uso con fakes.
3. **API + MySQL**
   - Schemas, rutas, errores, repositorio, Unit of Work, Alembic.
   - Tests de integración y API.
4. **Frontend**
   - Tipos, servicios, store Pinia, vistas y componentes.
   - Tests unitarios de componentes/store/composables.
5. **E2E, Docker y CI**
   - Playwright del flujo principal.
   - `docker compose up` funcional desde cero.
   - GitHub Actions en verde.
6. **Documentación final**
   - README completo con ejemplos y tabla de decisiones.
   - Índice de conversaciones LLM.
   - Revisión final: ejecutar todo desde cero siguiendo el README.

Si una etapa falla, detenerse en esa etapa y resolverla antes de seguir.
No maquillar resultados ni reportar tests que no se ejecutaron.

---

# CRITERIOS DE ACEPTACIÓN

- `docker compose up` levanta MySQL, backend y frontend y la app funciona
  en el navegador siguiendo solo el README.
- El cálculo de rebalanceo cumple los ejemplos FRACTIONAL y WHOLE del prompt.
- Están cubiertos y testeados:
  - precio que baja
  - precio cero con ambas políticas
  - precio negativo
  - precio ausente/vencido
  - cliente nuevo sin asignación, sin fondos y primer depósito
  - FULL e INVEST_ONLY
  - umbral mínimo y drift tolerance
  - convergencia/idempotencia
  - invariante de caja al centavo
- Cobertura del dominio `>= 95%`.
- Backend y frontend pasan lint, typecheck y tests en CI.
- E2E principal pasa: crear portafolio FRACTIONAL → asignación 40/60 →
  depósito 1000 → ver BUY $400 META / BUY $600 AAPL.
- Un revisor entiende la solución leyendo `domain/portfolio.py` y el README,
  incluidos el proceso de pensamiento y los casos borde.
- Las conversaciones con LLMs están indexadas en `docs/llm-conversations/`
  o queda explícitamente indicado qué export manual falta antes de publicar.
- El resumen final de entrega incluye:
  - qué se construyó
  - cómo correrlo
  - resultados reales de tests/lint/typecheck/build
  - supuestos o limitaciones no cubiertas
  - próximos pasos manuales míos, si existen
```

Ese reemplaza a todas las versiones anteriores del prompt.
